#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import json
import logging
import os
import time
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin

import attr
import msgpack
import pendulum
import redis
import requests
from redis import exceptions
from tinydb import TinyDB

from elsawebsite import settings
from ..commons.crm_utils import Singleton

logger = logging.getLogger(__name__)
logger.debug(f"""ZOHO CRM AUTHENTICATOR::: STARTING......""")
server_env = "DEV" if settings.ENVIRON == "DEV" or os.getenv("IS_GITLAB_CI") else "PROD"
rerun = 0

_PERSISTENCE_NAME = "zoho_crm_token"


def get_token_simple_way():
    try:
        _data = {}
        _path = PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("zohocrm_oauthtokens.json")
        with open(_path, 'r') as f:
            _data = json.load(f)
        if _data:
            _tmp = _data.get(_PERSISTENCE_NAME, {})
            _max = 1
            for key in _tmp.keys():
                _key = int(key)
                if _key > _max:
                    _max = _key
            return _tmp.get(str(_max), {})
    except:
        logger.exception('get_token_simple_way')
    return {}


@attr.s(repr=False)
class TokenHandler(metaclass=Singleton):

    def __attrs_post_init__(self):
        self.base_url: str = settings.ZOHO_CRM_V6_BASE_URL
        self.base_auth_url: str = settings.ZOHO_CRM_REFRESH_TOKEN_URL
        self.redirect_uri: str = settings.ZOHO_CRM_REDIRECT_URI
        self.scope: str = settings.ZOHO_CRM_SCOPE
        # self.client_id: str = settings.ZOHO_CRM_CLIENT_ID  # someone delete it https://api-console.zoho.com
        # self.client_secret: str = settings.ZOHO_CRM_CLIENT_SECRET
        # self.refresh_token: str = settings.ZOHO_CRM_REFRESH_TOKEN
        self.client_id: str = settings.ZOHO_CLIENT_ID
        self.client_secret: str = settings.ZOHO_CLIENT_SECRET
        self.refresh_token: str = settings.ZOHO_REFRESH_TOKEN

    def __repr__(self):
        return object.__repr__(self)

    def token_controller(self) -> str:
        try:
            try:
                _saved_token: dict = TokenPersistenceHandler().get_token
            except:
                logger.exception('token_controller')
                time.sleep(1)
                try:
                    _saved_token: dict = TokenPersistenceHandler().get_token
                except:
                    _saved_token = get_token_simple_way()

            logger.warning(f"{type(self).__name__}::: Get from Database:::  {_saved_token}")
            if _saved_token is not None:
                access_token = _saved_token.get("access_token")

                if not access_token:
                    return self.refresh_access_token()

                if access_token:
                    now: int = pendulum.now("UTC").int_timestamp
                    token_expired_in: int = int((int(_saved_token.get("expired_time")) - now) / 60)
                    if token_expired_in > 0:
                        return access_token

                    elif token_expired_in <= 0:
                        logger.warning(f"{type(self).__name__}::: Access token has expired, try to refresh new one")
                        return self.refresh_access_token()

            if _saved_token is None:
                # Avoid can't get token from redis
                logger.warning(f"{type(self).__name__}::: Access token is empty, request new token from Zoho")
                return self.refresh_access_token()

        except Exception as ex:
            raise ex

    def refresh_access_token(self):
        global rerun
        logger.warning(f"{type(self).__name__}::: Refresh new token from server.....")
        url = (urljoin(self.base_auth_url, "token") +
               f"?refresh_token={self.refresh_token}"
               f"&client_id={self.client_id}"
               f"&client_secret={self.client_secret}"
               "&grant_type=refresh_token")
        response = requests.post(url=url)

        try:
            if response.status_code == 200:
                response_json = response.json()
                access_token = response_json.get("access_token")
                if not access_token:
                    logger.error(f'zohoooo: {url} {response.text}')
                    rerun += 1
                    if rerun < 3:
                        time.sleep(1)
                        access_token = self.refresh_access_token()
                        return access_token
                rerun = 0
                self._persistence_token(access_token)

                return access_token

        except Exception as ex:
            raise ex

    def _persistence_token(self, access_token):
        now = pendulum.now("UTC")
        created_time = now.to_datetime_string()
        expired_time = now.add(minutes=30).int_timestamp
        dict_obj = {
            "created_time": created_time,
            "access_token": access_token,
            "expired_time": str(expired_time)
        }

        try:
            TokenPersistenceHandler().set_token(dict_obj=dict_obj)
            logger.info(f"{type(self).__name__}::: Update new token successfully Token::: {access_token}")
        except Exception as er:
            msg = f"An error occurred while saving the token!!!::: {er}"
            raise msg

    def _token_health_check(self, access_token):
        logger.debug(f"token_health_check::: Token health checking.........")
        super_admin_crm_user_id = 3360854000000161021  # Do not change this id
        url = (urljoin(self.base_url, "users") +
               f"/{super_admin_crm_user_id}")
        response = requests.get(url=url, headers={"Authorization": "Zoho-oauthtoken " + access_token})
        response = response.json()

        if 'users' in response.keys():
            if str(response['users'][0]['id']) == str(super_admin_crm_user_id):
                logger.info(f"token_health_check::: {access_token} is VALID")
                return True

        elif 'code' in response.keys():
            # TODO: Check another case if token expired
            if 'INVALID_TOKEN' in response['code']:
                logger.error(f"token_health_check::: TOKEN INVALID, try refresh new one")
                return False


class TokenPersistenceHandler:

    persistence_name = _PERSISTENCE_NAME

    @property
    def persistence_connect_handle(self):
        # if server_env == "PROD":
        #     return redis.Redis(host=os.getenv('REDIS_DB_HOST'),
        #                        port=6379,
        #                        db=1,
        #                        )
        #
        # else:
        tiny_db = TinyDB(
            PurePosixPath(settings.MAIN_DIR + "/elsa_dw/misc").joinpath("zohocrm_oauthtokens.json"),
            sort_keys=True,
            indent=4,
            separators=(',', ': ')
        )
        return tiny_db.table(self.persistence_name)

    def set_token(self, dict_obj):
        # if server_env == "PROD":
        #     try:
        #         self._set_token_to_redis(dict_obj=dict_obj)
        #     except exceptions.RedisError as e:
        #         msg = f"Can not get response from Redis, causing {e}"
        #         raise msg
        # else:
        self.persistence_connect_handle.insert(dict_obj)

    @property
    def get_token(self) -> dict:
        # if server_env == "PROD":
        #     try:
        #         return self._get_token_from_redis()
        #     except exceptions.ResponseError as er:
        #         logger.error(f"{type(self).__name__}::: Can not get response from Redis, cause {er}")
        #     except Exception as e:
        #         raise e
        # else:
        return self.persistence_connect_handle.get(
            doc_id=len(self.persistence_connect_handle)
            # always returns a last record
        )

    # def _set_token_to_redis(self,
    #                         dict_obj: dict,
    #                         ):
    #     return self.persistence_connect_handle.set(name=self.persistence_name,
    #                                                value=msgpack.packb(dict_obj))
    #
    # def _get_token_from_redis(self) -> dict:
    #     try:
    #         o = self.persistence_connect_handle.get(name=self.persistence_name)
    #     except:
    #         o = None
    #
    #     if o is not None:
    #         return msgpack.unpackb(o)
    #     else:
    #         dump_token = {
    #             "access_token": "1000.6e4c6d8eb82aa09e8ddecf7c33e9fe53.dcea05cb8a17b729352c204ed2384d81",
    #             "created_time": "2020-10-11 20:47:27",
    #             "expired_time": "1602427347"
    #         }
    #         # # dump_token avoid Error when mem cache is null
    #         self.persistence_connect_handle.set(name=self.persistence_name,
    #                                             value=msgpack.packb(dump_token))
    #         return dump_token
