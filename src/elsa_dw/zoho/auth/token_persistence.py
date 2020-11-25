#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging

import attr
import msgpack
from redis import exceptions

from ..commons.crm_settings import mem_cache_handle

logger = logging.getLogger(__name__)


@attr.s
class TokenPersistence:

    def __attrs_post_init__(self):
        self.persistence_connection = mem_cache_handle()
        self.persistence_name = "zoho_crm_token"

    def set_token(self,
                  access_token_created_time: str,
                  access_token: str,
                  access_token_expired_time: str,
                  ):
        dict_obj = dict(created_time=access_token_created_time,
                        access_token=access_token,
                        expired_time=access_token_expired_time,
                        )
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
