#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import json
import logging

import attr

from .module import RecordModule
# from ..commons import APIResponseHandler

__all__ = ['DealsModule']
logger = logging.getLogger(__name__)


@attr.s
class DealsModule(RecordModule):
    module_name = attr.ib(default='Deals', init=False)

    def create_deal(self, records: dict = None):
        try:
            response = self._create(records=records)
            # logger.info(APIResponseHandler(response))
            return response
        except Exception as e:
            logger.error(e)
            raise e

    def get_deal_by_deal_id(self, record_id: str, params={}, fields=()):
        """
        Returns the informations for single deal by deal id.
        """
        return self.get_single_record(record_id=record_id,
                                      params=params,
                                      fields=fields)

    def get_deal_owner(self, record_id):
        response = self.get_single_record(record_id=record_id,
                                          params={'fields': 'Owner'})
        if response.status_code == 200:
            return json.loads(response.text)['data'][0]['Owner']['id']
        else:
            raise RuntimeError(f"Can not found record {record_id} on module {self.module_name}."
                               f"Cause {response.status_code} with {response.reason}")

    def update_deal_info(self, record_id: str, data):
        return self.update_record(record_id=record_id, data=data)

    @property
    def check_deleted_lead(self):
        response = self.session.request(method="GET",
                                        url=f"{self.module_name}/deleted?type=all")
        response = json.loads(response.text)['data']
        return response
