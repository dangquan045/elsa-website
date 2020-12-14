#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import requests
import json
logger = logging.getLogger(__name__)

__all__ = ['APIResponseHandler']


class APIResponseHandler(Exception):
    """
    This is the custom exception class for handling for Client Library exceptions
    """
    message = 'Response for {url} with status_code: {status_code}. ' \
              'Response Code: {err_code}. Response Contents: {err_message}. Details: {details}'

    def __init__(self, response: requests.Response, ext_msg=None):
        self.response_loads = json.loads(response.text)['data'][0]
        self.url = response.url
        self.status_code = response.status_code
        self.response_code = self.response_loads['code']
        self.response_details = self.response_loads['details']
        self.response_msg = self.response_loads['message']

        Exception.__init__(self, self.status_code, ext_msg)

    def __str__(self):
        return self.message.format(url=self.url, status_code=self.status_code, err_code=self.response_code,
                                   err_message=self.response_msg, details=self.response_details,
                                   )
