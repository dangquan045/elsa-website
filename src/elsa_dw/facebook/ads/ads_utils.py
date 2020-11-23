#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import logging
import sys
import time
from functools import wraps

import backoff
from facebook_business.api import FacebookRequestError

logger = logging.getLogger(__name__)


class FacebookAdsHookException(Exception):
    pass


class InsightsJobTimeout(FacebookAdsHookException):

    @classmethod
    def error_message(cls, job_id, duration_time):
        msg = (f'Insights job {job_id} did not start after {duration_time} seconds. '
               'This is an intermittent error and may resolve itself on subsequent queries to the Facebook '
               'api. '
               'You should deselect fields from the schema that are not necessary,'
               'as that may help improve the reliability of the Facebook api.')
        return msg


def retry_pattern(backoff_type, exception, **wait_gen_kwargs):
    def is_relevance_score(exception_msg):
        if getattr(exception_msg, "body", None):
            return exception_msg.body().get("error", {}).get(
                "message") == "(#100) relevance_score is not valid for fields param. please check " \
                              "https://developers.facebook.com/docs/marketing-api/reference/ads-insights/ for all " \
                              "valid values "
        else:
            return False

    def log_retry_attempt(details):
        _, exception_msg, _ = sys.exc_info()
        if is_relevance_score(exception_msg):
            raise Exception from exception_msg
        logger.exception(exception_msg)
        logger.info(f"Caught retryable error after {details['tries']} tries. "
                    f"Waiting {details['wait']} more seconds then retrying...")

    def should_retry_api_error(exception_msg):
        if isinstance(exception_msg, FacebookRequestError):
            return exception_msg.api_transient_error() or exception_msg.api_error_subcode() == 99 or is_relevance_score(
                exception_msg)
        elif isinstance(exception_msg, InsightsJobTimeout):
            return True
        return False

    return backoff.on_exception(
        backoff_type,
        exception,
        jitter=None,
        on_backoff=log_retry_attempt,
        giveup=lambda exc: not should_retry_api_error(exc),
        **wait_gen_kwargs
    )


def rate_limiting(func):
    """Wraps the function and applies an exponentially increasing sleep time
    if a rate limiting error occurs

    Args:
        func: A function that should be rate limited

    Returns:
        The result of the wrapped function

    """

    @wraps(func)
    def func_wrapper(*args, **kwargs):
        # Retry counter for rate limiting
        number_of_attempts = 0
        while True:
            try:
                return func(*args, **kwargs)
            except FacebookRequestError as e:
                if number_of_attempts < 7:
                    duration = 60 * 2 ** number_of_attempts
                    logger.warning(e.get_message())
                    logger.warning(e.api_error_message())
                    logger.info(f'Retry #{number_of_attempts} in {duration} seconds')
                    time.sleep(duration)
                    number_of_attempts += 1
                else:
                    raise

    return func_wrapper
