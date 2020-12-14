#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import attr
import requests
import json
import functools
from typing import Iterator
import logging
from requests import RequestException
import httpx
import asyncio
from ..auth.token_handler import TokenHandler, TokenPersistenceHandler
from ..auth import token_updater
from elsawebsite import settings
from ..commons.crm_exceptions import APIResponseHandler
from .leads import LeadsModule
from .contacts import ContactsModule
from .deals import DealsModule
import re

__all__ = ['CRMClient']

logger = logging.getLogger(__name__)
token_updater.zoho_token_updater()


def content_type(response, **patterns):
    """Return name for response's content-type based on regular expression matches."""
    ct = response.headers.get('content-type', '')
    matches = (name for name, pattern in patterns.items() if re.match(pattern, ct))
    return next(matches, '')


@attr.s
class OAuthClient(requests.Session):
    """A Client which sends requests to CRM server.
    Returns always request.Response
    """

    zoho_token = attr.ib()

    def __attrs_post_init__(self):
        super().__init__()
        self.access_token = self.zoho_token

    @property
    def access_token(self) -> str:
        if self.zoho_token is not None:
            return self.zoho_token

    @access_token.setter
    def access_token(self, new_token: str):
        self.zoho_token = new_token
        self.headers.update({"Authorization": f"Zoho-oauthtoken {new_token}",
                             "Content-Type": "application/json"
                             })
        logger.info(f"{type(self).__name__}:::[INVESTIGATE] {self.headers}")

    @staticmethod
    def check_for_error(response: requests.Response):

        if response.status_code == 401:
            msg = "AUTHORIZATION ERROR::: status_code: 401 ,Invalid API key provided, try to refresh new token"
            logger.error(msg)
            TokenHandler().token_controller()

    def request(self, method, url, *args, **kwargs):
        """Send request with relative or absolute path and return response."""
        url = settings.ZOHO_CRM_BASE_URL + url.lstrip("/")
        response: requests.Response = None
        try:
            response = super().request(method, url, *args, **kwargs)
            response.raise_for_status()
            self.check_for_error(response=response)
        except RequestException as ex:
            raise APIResponseHandler(response, ex)
        except Exception as e:
            raise e

        return response


@attr.s
class ResourceOAuthClient(OAuthClient):
    """A client which returns json content"""
    content_type = functools.partial(content_type, text='text/', json=r'application/(\w|\.)*\+?json')

    def __attrs_post_init__(self):
        super().__attrs_post_init__()

    def request(self, method, url, *args, **kwargs):
        """Send request with path and return processed content."""
        url = settings.ZOHO_CRM_BASE_URL + url.lstrip("/")
        response: requests.Response = None
        try:
            response = super().request(method, url, *args, **kwargs)
            response.raise_for_status()
            self.check_for_error(response=response)
            if self.content_type(response) == 'json':
                response = response.json()
            response = response.text if response.encoding else response.content
        except RequestException as ex:
            raise APIResponseHandler(response, ex)
        except Exception as e:
            raise e

        return response

    def iter(self, url, *args, **kwargs) -> Iterator:
        """Iterate lines or chunks from streamed GET request."""
        response = super().request(method='GET', url=url, stream=True, *args, **kwargs)
        self.check_for_error(response=response)
        response.raise_for_status()
        content_type = self.content_type(response)
        if content_type == 'json':
            response.encoding = response.encoding or 'utf8'
            return map(json.loads, response.iter_lines(decode_unicode=True))
        if response.encoding or content_type == 'text':
            return response.iter_lines(decode_unicode=response.encoding)
        return iter(response)

    __iter__ = iter

    def __call__(self, **params):
        return self.get(**params)


@attr.s(repr=False)
class CRMClient:

    process_content = attr.ib(default=False)
    crm_token = TokenPersistenceHandler().get_token.get("access_token")

    def __attrs_post_init__(self):
        self.auth_client = ResourceOAuthClient(self.crm_token) if self.process_content else OAuthClient(self.crm_token)
        self.leads = LeadsModule(self.auth_client)
        self.contacts = ContactsModule(self.auth_client)
        self.deals = DealsModule(self.auth_client)

