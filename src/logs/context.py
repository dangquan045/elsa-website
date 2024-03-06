import json
from contextvars import ContextVar
import logging

import sentry_sdk
from sentry_sdk import set_user

from django.conf import settings
# from sentry_sdk.integrations.logging import SentryHandler

from elsawebsite.utils.throttling import real_ip
# is it change follow new request or need to move into wrapper class?
ctx_request = ContextVar('request')
ctx_user = ContextVar('ctx_user')
ctx_ip = ContextVar('ctx_ip')
ctx_scope = ContextVar('scope')
ctx_logger = ContextVar('logger')
ctx_slack = ContextVar('slack')
ALLOW_SCOPES = settings.ALLOW_LOGGING_SCOPES


def get_request_data(request):
    try:
        body = json.loads(request.body)
    except:
        body = {}
    cookie = request.COOKIES
    get_data = {key: request.GET.get(key) for key in request.GET.dict() if key != 'password'}
    post_data = {key: request.POST.get(key) for key in request.POST.dict() if key != 'password'}
    body_data = {key: body.get(key) for key in body if key != 'password'}
    user_email = post_data.get('email') or body_data.get('email') or get_data.get('email') or cookie.get('email')
    return {
        'get_data': get_data,
        'post_data': post_data,
        'body_data': body_data,
        'user_email': user_email
    }


class InjectingFilter(logging.Filter):
    """
    A filter which injects context-specific information into logs and ensures
    that only information for a specific scope is included in its log
    """
    def filter(self, record):
        record.request_data = ctx_request.get()
        record.ip = ctx_ip.get()
        record.user = ctx_user.get('unknown')
        record.scope = ctx_scope.get()
        return record.scope in ALLOW_SCOPES


f = InjectingFilter()
formatter = logging.Formatter('%(asctime)s.%(msecs)03d %(levelname)s [%(name)s:%(lineno)d] %(message)s '
                              '%(ip)s %(user)s %(request_data)s')
handler = logging.StreamHandler()
handler.setFormatter(formatter)
handler.addFilter(f)
# handler_sentry = SentryHandler()


class CustomAdapter(logging.LoggerAdapter):
    """
    This example adapter expects the passed in dict-like object to have a
    'connid' key, whose value in brackets is prepended to the log message.
    """
    def process(self, msg, kwargs):
        # add scope
        return '[%s] [errorline: %s] %s %s' % (self.logger.name,
                                               self.extra.get('errorline', 'errorline'),
                                               self.extra.get('errormessage', 'errormessage'), msg), kwargs


def get_logger(name, json_extra):
    logger = logging.getLogger(name)
    logger.addHandler(handler)
    # logger.addHandler(handler_sentry)
    return CustomAdapter(logger, json_extra)


def create_log_context_decorator_for_class(scope='all', logger='', slack_channel=''):
    def log_context(cls):
        class WrapperClass(cls):
            # create context vars?
            def __init__(self):
                super(WrapperClass, self).__init__()
                # super(WrapperClass, self).
                setattr(cls, 'set_user', self.set_user)

            @staticmethod
            def set_user(user):
                ctx_user.set(user.get('email') or user.get('id') or user.get('username'))
                set_user(user)

            def set_request_context(self, request):
                ctx_request.set(get_request_data(request))
                ctx_ip.set(real_ip(request))
                ctx_scope.set(scope)
                ctx_logger.set(logger)
                ctx_slack.set(slack_channel)

            def log_unexpected_response(self, response):
                # clear context?
                # handle if not response? 500 server error?
                pass

            def get(self, request):
                self.set_request_context(request)
                response = super(WrapperClass, self).get(request)
                self.log_unexpected_response(response)
                return response

            def post(self, request):
                self.set_request_context(request)
                response = super(WrapperClass, self).post(request)
                self.log_unexpected_response(response)
                return response

        return WrapperClass
    return log_context