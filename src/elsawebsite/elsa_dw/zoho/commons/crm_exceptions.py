#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging

logger = logging.getLogger(__name__)

__all__ = ['APIException']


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


class CRMException(Exception):
    """
    This is the custom exception class for handling for Client Library exceptions
    """
    message = 'Error occurred for {url}. Error Code: {code}. Response Error_content: {err_message}'

    def __init__(self, url, status_code, err_message, exception_code='error'):
        self.url = url
        self.status_code = status_code
        self.error_message = err_message
        self.error_code = exception_code
        Exception.__init__(self, status_code)

    def __str__(self):
        return self.message.format(url=self.url,
                                   code=self.status_code,
                                   err_message=self.error_message,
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

