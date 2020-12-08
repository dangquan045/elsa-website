#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr
import requests
import logging
from ..commons.crm_settings import crm_envar_settings
from .leads import LeadsModule
from ..auth.authenticator import OAuthenticator

__all__ = ['CRMClient']

logger = logging.getLogger(__name__)


@attr.s
class OAuthenticator(requests.Session):

    zoho_token = attr.ib()

    def __attrs_post_init__(self):
        super().__init__()
        # self.headers.update({"Authorization": f"Zoho-oauthtoken {self._access_token}",
        #                      "Content-Type": "application/json"
        #                      })
        self.access_token = self.zoho_token
        logger.info(self.headers)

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
            msg = "AUTHORIZATION ERROR::: status_code: 401 ,Invalid API key provided"
            logger.error(msg)

    def request(self, method, url, *args, **kwargs):
        url = crm_envar_settings.BASE_URL + url.lstrip("/")
        response = super().request(method, url, *args, **kwargs)
        self.check_for_error(response=response)
        return response


@attr.s
class CRMClient:

    crm_token = attr.ib()

    def __attrs_post_init__(self):
        self.session = OAuthenticator(self.crm_token)
        self.leads = LeadsModule(session=self.session)

        # self.deals = DealsModule(session=self.session)
        # self.contacts = ContactsModule(module_name='Contacts')
        # self.users = UsersModule()
        # self.settings = ModuleManagement()







