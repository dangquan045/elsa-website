#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import requests
import json
logger = logging.getLogger(__name__)

__all__ = ['APIException', 'CRMAPIException']


class APIException(Exception):
    def __init__(self, response=None, text=None, err_message=None):
        self.response = response
        self.err_message = err_message
        if text is not None:
            super().__init__(text, err_message)
        else:
            response = response if isinstance(response, dict) else response.json()
            super().__init__(f"{response['code']} - {response['message']} - {response['details']}")

    def __str__(self):
        return self.err_message


class CRMAPIException(Exception):
    """
    This is the custom exception class for handling for Client Library exceptions
    """
    message = 'Error occurred for {url} with status_code: {status_code}. ' \
              'Error Code: {err_code}. Response Error_content: {err_message}. Details: {details}'

    def __init__(self, response: requests.Response):
        self.response_loads = json.loads(response.text)['data'][0]
        self.url = response.url
        self.status_code = response.status_code
        self.error_code = self.response_loads['code']
        self.error_detials = self.response_loads['details']
        self.error_message = self.response_loads['message']

        Exception.__init__(self, self.status_code)

    def __str__(self):
        return self.message.format(url=self.url,
                                   status_code=self.status_code,
                                   err_code=self.error_code,
                                   err_message=self.error_message,
                                   details=self.error_detials,
                                   )


class BaseError(Exception):
    message = 'Unkown Error'

    def __str__(self):
        return self.message


class OAuthenException(BaseError):
    pass


class CRMRuntimeError(RuntimeError):
    pass


class TokenPersistenceError(BaseError):
    message = "An error occurred while getting the token!!!"


class GetConvertedLeadError(BaseError):
    pass


class InvalidLeadsModuleError(BaseError):
    message = "Record(s) does not exist in Leads Module"


class InvalidDealsModuleError(BaseError):
    message = "Record(s) does not exist in Deals Module"


class AuthorizationError(BaseError):
    message = "HTTP 401 ERROR::: Invalid API key provided"


class NoPermissionError(BaseError):
    pass


class MandatoryKeyNotFoundError(BaseError):
    pass


class InvalidDataError(BaseError):
    pass


class InvalidDataRIndexError(BaseError):
    pass


class MandatoryFieldNotFoundError(BaseError):
    pass


class InvalidDataTypeError(BaseError):
    pass

