#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import json
import logging
from typing import Optional
from urllib.parse import urljoin, parse_qsl, urlsplit

import attr
import pendulum
import requests

from ..auth.token_persistence import TokenPersistence
from ..commons import crm_exceptions
from ..commons.crm_settings import crm_envar_settings

logger = logging.getLogger(__name__)


@attr.s
class OAuthenticator(requests.Session):
    """
    This class is to load OAuth configurations and generate OAuth related tokens
    """
    _access_token: str = None

    def __attrs_post_init__(self):
        super().__init__()
        self.base_url: str = crm_envar_settings.BASE_URL
        self.base_auth_url: str = crm_envar_settings.REFRESH_TOKEN_URL
        self.redirect_uri: str = crm_envar_settings.REDIRECT_URI
        self.scope: str = crm_envar_settings.SCOPE
        self.client_id: str = crm_envar_settings.CLIENT_ID
        self.client_secret: str = crm_envar_settings.CLIENT_SECRET
        self.refresh_token: str = crm_envar_settings.REFRESH_TOKEN

        if self.refresh_token is not None:
            self.token_controller()

    @property
    def access_token(self) -> str:
        if self._access_token is None:
            self.token_controller()
        return self._access_token

    @access_token.setter
    def access_token(self, new_token: str) -> requests.Session().headers:
        self._access_token = new_token
        self.headers.update({"Authorization": f"Zoho-oauthtoken {new_token}",
                             "Content-Type": "application/json"
                             })
        logger.info(f"{self.__class__.__name__}::: headers updated")
        logger.info(f"{self.__class__.__name__}:::[INVESTIGATE] {self.headers}")

    def authorization_url(self):
        return (urljoin(self.base_auth_url, "auth") +
                f"?scope={self.scope}"
                f"&client_id={self.client_id}"
                "&response_type=code"
                "&access_type=offline"  # set this value as offline if you want to generate the refresh token.
                f"&redirect_uri={self.redirect_uri}")

    def convert_grant_token(self,
                            grant_token: str = None,
                            url_with_grant_token: str = None) -> str:
        grant_token = grant_token or parse_qsl(urlsplit(url_with_grant_token).query)["code"]
        url = urljoin(self.base_auth_url, "token")
        params = dict(code=grant_token,
                      redirect_uri=self.redirect_uri,
                      client_id=self.client_id,
                      client_secret=self.client_secret,
                      grant_type="authorization_code",
                      )

        response = requests.post(url=url, params=params)
        response.raise_for_status()

        return response.json()

    def token_controller(self):
        try:
            _saved_token: dict = TokenPersistence().get_token
        except crm_exceptions.TokenPersistenceError:
            raise crm_exceptions.TokenPersistenceError(
                "An error occurred while getting the token!!!"
            )

        if _saved_token is None:
            logger.info("access token is empty, request new token from Zoho")
            self.refresh_access_token()

        elif _saved_token is not None:
            now: int = pendulum.now(tz="Asia/Ho_Chi_Minh").int_timestamp
            token_expired_in: int = int((int(_saved_token.get("expired_time")) - now) / 60)

            if self._access_token is None:
                if token_expired_in > 0:
                    logger.info(f"Access token will be expired after {token_expired_in} minutes")
                    # Save new access_token to persistence
                    try:
                        self.access_token = TokenPersistence().get_token.get("access_token")
                    except crm_exceptions.TokenPersistenceError:
                        raise crm_exceptions.TokenPersistenceError(
                            "An error occurred while getting the token!!!"
                        )

                else:
                    logger.info("Access token has expired")
                    self.refresh_access_token()

    def _persistence_token(self, response_json):
        self._access_token = response_json.get("access_token")
        # Convert expired time to timestamp
        now = pendulum.now(tz="Asia/Ho_Chi_Minh")
        created_time = now.to_datetime_string()
        expired_time = now.add(minutes=54).int_timestamp

        if self._access_token is not None:

            try:
                TokenPersistence().set_token(access_token_created_time=created_time,
                                             access_token=self._access_token,
                                             access_token_expired_time=str(expired_time),
                                             )
                self.access_token = self._access_token
                logger.info(f"Access token will expire after 54 minutes")
            except crm_exceptions.TokenPersistenceError:
                raise crm_exceptions.TokenPersistenceError(
                    "An error occurred while saving the token!!!"
                )

    def refresh_access_token(self):
        url = (urljoin(self.base_auth_url, "token") +
               f"?refresh_token={self.refresh_token}"
               f"&client_id={self.client_id}"
               f"&client_secret={self.client_secret}"
               "&grant_type=refresh_token")
        response = requests.post(url=url)
        response.raise_for_status()
        try:
            self._persistence_token(response.json())
        except crm_exceptions.CRMRuntimeError:
            raise crm_exceptions.CRMRuntimeError(f"{response.json()} does not contain access_token key")

    @staticmethod
    def check_for_error(response: requests.request) -> str:

        data = response.get("current_value")
        if data and len(data) == 1 and "status" in data[0] and data[0]["status"] == "error":
            raise crm_exceptions.APIException(response=data[0])

    # def header_handler(self, _response_header, _response_body):
    #     # TODO: Finish this one
    #     if _response_header:
    #         if 'X-ACCESSTOKEN-RESET' in _response_header:
    #             # TODO: Check expires time => try to update back to token persistence
    #             # self.token_controller()
    #             pass
    #
    #     if _response_body:
    #         try:
    #             if _response_body.get('status_code') == 400:
    #                 pass
    #             elif _response_body.get('status_code') == 401:
    #                 raise crm_exceptions.AuthorizationError
    #
    #         except crm_exceptions.AuthorizationError as er:
    #             logger.error(er)
    #             self.token_controller()

    def request(self, method, url, *args, **kwargs) -> Optional[dict]:

        url = self.base_url + url.lstrip("/")
        response = super().request(method, url, *args, **kwargs)
        # self.header_handler(
        #     _response_header=response.headers,
        #     _response_body={
        #         'status_code': response.status_code,
        #         'elapsed': response.elapsed,
        #         'reason': response.reason
        #     }
        # )

        # print(response.headers)
        # logger.info(response.headers)

        if response.status_code == 200:  # 200
            response = response.json()

        elif response.status_code in [201, 202]:  # insert succeeded, 201
            response = response.json()

        elif response.status_code == 204:
            return response

        elif response.status_code == 404:
            self.token_controller()

        else:
            response = response.json()
            self.check_for_error(response)

        return response
