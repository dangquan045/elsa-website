#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr
import requests
import logging
from ..auth.token_handler import TokenHandler, TokenPersistenceHandler
from ..auth import token_updater
from elsawebsite import settings
from .leads import LeadsModule
from .contacts import ContactsModule
from .deals import DealsModule

__all__ = ['CRMClient']

logger = logging.getLogger(__name__)
token_updater.zoho_token_updater()


@attr.s
class OAuthenticator(requests.Session):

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
        logger.info(f"{self.__class__.__name__}::: headers updated")
        logger.info(f"{self.__class__.__name__}:::[INVESTIGATE] {self.headers}")

    @staticmethod
    def check_for_error(response: requests.Response):

        if response.status_code == 401:
            # TODO: Get new token
            msg = "AUTHORIZATION ERROR::: status_code: 401 ,Invalid API key provided, try to refresh new token"
            logger.error(msg)
            TokenHandler().token_controller()

    def request(self, method, url, *args, **kwargs):
        url = settings.ZOHO_CRM_BASE_URL + url.lstrip("/")
        response = super().request(method, url, *args, **kwargs)
        self.check_for_error(response=response)
        return response


@attr.s
class CRMClient:

    crm_token = TokenPersistenceHandler().get_token.get("access_token")

    def __attrs_post_init__(self):
        self.session = OAuthenticator(self.crm_token)
        self.leads = LeadsModule(session=self.session)
        self.contacts = ContactsModule(session=self.session)
        self.deals = DealsModule(session=self.session)








