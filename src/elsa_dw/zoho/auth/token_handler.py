#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
from urllib.parse import urljoin
import attr
import pendulum
import requests
import msgpack
from redis import exceptions

from ..commons.crm_settings import crm_envar_settings, mem_cache_handle
from ..commons.crm_utils import Singleton

logger = logging.getLogger(__name__)
logger.info(f"""ZOHO CRM AUTHENTICATOR::: STARTING......""")


@attr.s(repr=False)
class TokenHandler(metaclass=Singleton):

    def __attrs_post_init__(self):
        self.base_url: str = crm_envar_settings.BASE_URL
        self.base_auth_url: str = crm_envar_settings.REFRESH_TOKEN_URL
        self.redirect_uri: str = crm_envar_settings.REDIRECT_URI
        self.scope: str = crm_envar_settings.SCOPE
        self.client_id: str = crm_envar_settings.CLIENT_ID
        self.client_secret: str = crm_envar_settings.CLIENT_SECRET
        self.refresh_token: str = crm_envar_settings.REFRESH_TOKEN

    def __repr__(self):
        return object.__repr__(self)

    def token_controller(self) -> str:
        try:
            _saved_token: dict = TokenPersistenceHandler().get_token
            logger.info(f"{__class__.__name__}::: Get from Redis:::  {_saved_token}")
            if _saved_token is not None:
                access_token = _saved_token.get("access_token")
                now: int = pendulum.now('UTC').int_timestamp
                token_expired_in: int = int((int(_saved_token.get("expired_time")) - now) / 60)
                # if token_expired_in < 53:
                #     logger.error("[DEBUG ONLY]: try to refresh new one")
                #     self.refresh_access_token()

                if token_expired_in > 0:
                    if self._token_health_check(access_token=access_token):
                        logger.info("Access token will be expired after %d minutes" % token_expired_in)
                        return access_token

                    else:
                        logger.info("Access token has expired or Invalid, try to refresh new one")
                        self.refresh_access_token()
                else:
                    logger.info("Access token has expired, try to refresh new oneS")
                    self.refresh_access_token()

            if _saved_token is None:
                # Avoid can't get token from redis
                logger.info("Access token is empty, request new token from Zoho")
                self.refresh_access_token()

        except Exception as ex:
            raise ex

    def refresh_access_token(self):
        logger.info(f"{__class__.__name__}::: Refresh new token from server.....")
        url = (urljoin(self.base_auth_url, "token") +
               f"?refresh_token={self.refresh_token}"
               f"&client_id={self.client_id}"
               f"&client_secret={self.client_secret}"
               "&grant_type=refresh_token")
        response = requests.post(url=url)
        response.raise_for_status()
        try:
            if response.status_code == 200:
                response_json = response.json()
                try:
                    access_token = response_json.get("access_token")
                    self._persistence_token(access_token)
                    return access_token

                except Exception as ex:
                    logger.exception(ex)

        except Exception as ex:
            logger.exception(ex)

    @staticmethod
    def _persistence_token(access_token):
        logger.info(f"{__class__.__name__}::: Updating new token to Redis. Token::: {access_token}")
        now = pendulum.now('UTC')
        created_time = now.to_datetime_string()
        expired_time = now.add(minutes=50).int_timestamp
        dict_obj = {
            'created_time': created_time,
            'access_token': access_token,
            'expired_time': str(expired_time)
        }

        try:
            TokenPersistenceHandler().set_token(dict_obj=dict_obj)
            logger.info("Update new token successfully")
        except Exception as er:
            logger.error(f"An error occurred while saving the token!!!::: {er}")
            raise er

    def _token_health_check(self, access_token):
        logger.info("Token health checking.........")
        super_admin_crm_user_id = 3360854000000161021  # Do not change this id
        url = (urljoin(self.base_url, "users") +
               f"/{super_admin_crm_user_id}")
        response = requests.get(url=url, headers={"Authorization": "Zoho-oauthtoken " + access_token})
        response = response.json()

        if 'users' in response.keys():
            if str(response['users'][0]['id']) == str(super_admin_crm_user_id):
                logger.info("TOKEN VALID")
                return True

        elif 'code' in response.keys():
            # TODO: Check another case if token expired
            if 'INVALID_TOKEN' in response['code']:
                logger.error("TOKEN INVALID, try refresh new one")
                return False


@attr.s
class TokenPersistenceHandler:

    def __attrs_post_init__(self):
        self.persistence_name = "zoho_crm_token"

    def set_token(self, dict_obj):
        try:
            self._set_token_to_redis(dict_obj=dict_obj)
        except exceptions.RedisError as e:
            msg = f"Can not get response from Redis, causing {e}"
            raise msg

    @property
    def get_token(self) -> dict:
        try:
            return self._get_token_from_redis()
        except exceptions.ResponseError as er:
            logger.error(f"Can not get response from Redis, causing {er}")
        except Exception as e:
            raise e

    def _set_token_to_redis(self,
                            dict_obj: dict,
                            ):
        return mem_cache_handle().set(name=self.persistence_name,
                                      value=msgpack.packb(dict_obj))

    def _get_token_from_redis(self) -> dict:
        try:
            o = mem_cache_handle().get(name=self.persistence_name)
        except:
            o = None

        if o is not None:
            return msgpack.unpackb(o)
        else:
            dump_token = {
                "access_token": "1000.6e4c6d8eb82aa09e8ddecf7c33e9fe53.dcea05cb8a17b729352c204ed2384d81",
                "created_time": "2020-10-11 20:47:27",
                "expired_time": "1602427347"
            }
            # dump_token avoid Error when mem cache is null
            mem_cache_handle().set(name=self.persistence_name,
                                   value=msgpack.packb(dump_token))
            return dump_token

