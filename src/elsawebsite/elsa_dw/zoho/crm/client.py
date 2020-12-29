#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import functools
import json
import logging
import re
from typing import Iterator

import attr
import requests
from requests import RequestException

from elsawebsite import settings
from .contacts import ContactsModule
from .deals import DealsModule
from .leads import LeadsModule
from ..auth import token_updater
from ..auth.token_handler import TokenHandler, TokenPersistenceHandler
# from ..commons.crm_exceptions import APIResponseHandler

__all__ = ['CRMClient']

logger = logging.getLogger(__name__)
token_updater.zoho_token_updater()
# token_updater.blacklist_updater()


def content_type(response, **patterns):
    """Return name for response's content-type based on regular expression matches."""
    ct = response.headers.get('content-type', '')
    matches = (name for name, pattern in patterns.items() if re.match(pattern, ct))
    return next(matches, '')


class OAuthClient(requests.Session):
    """A Client which sends requests to CRM server.
    Returns always request.Response
    """
    def __init__(self, crm_token):
        super().__init__()
        self.crm_token = crm_token
        self.headers.update({"Authorization": f"Zoho-oauthtoken {self.crm_token}",
                             "Content-Type": "application/json"
                             })
        logger.debug(f"{type(self).__name__}:::[INVESTIGATE] {self.headers}")

    @staticmethod
    def check_for_error(response: requests.Response):

        if response.status_code == 401:
            msg = "AUTHORIZATION ERROR::: status_code: 401 ,Invalid API key provided, try to refresh new token"
            logger.error(msg)
            TokenHandler().token_controller()

    def request(self, method, url, *args, **kwargs):
        """Send request with relative or absolute path and return response."""
        url = settings.ZOHO_CRM_BASE_URL + url.lstrip("/")
        response = super().request(method, url, *args, **kwargs)
        return response


class CRMClient:

    def __init__(self, crm_token):
        self.crm_token = crm_token
        self.auth_client = OAuthClient(self.crm_token)
        self.leads = LeadsModule(self.auth_client)
        self.contacts = ContactsModule(self.auth_client)
        self.deals = DealsModule(self.auth_client)

