#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import attr
import requests
from .module import RecordModule

__all__ = ['DealsModule']
logger = logging.getLogger(__name__)


@attr.s
class DealsModule(RecordModule):
    module_name = attr.ib(default='Deals', init=False)

    def get_deal_by_deal_id(self, record_id: str, params={}, fields=()):
        """
        Returns the informations for single deal by deal id.
        """
        return self.get_single_record(record_id=record_id,
                                      params=params,
                                      fields=fields)

    # def get_deal(self, record_id: str, fields=()):
    #     response = self.get_single_record(record_id=record_id, fields=fields)
    #     if isinstance(response, dict):
    #         return response
    #     if not isinstance(response, dict):
    #         raise crm_exceptions.InvalidDealsModuleError
    #
    # def get_deals(self, fields):
    #     return self.get_multiple_records(fields=fields)
    #
    # def get_related_data(self, record_id: str, related_module_name: str):
    #     url = f"{self.module_name}/{record_id}/{related_module_name}"
    #
    #     return self.session.get(url=url)
    #
    # def search_deal(self,
    #                 fields=(),
    #                 start_page: int = 1,
    #                 per_page: int = 200,
    #                 criteria=None,
    #                 email=None,
    #                 phone=None,
    #                 word=None):
    #     assert any([criteria, email, phone, word]), 'Please specify search criteria'
    #     if not isinstance(fields, (list, tuple)):
    #         raise (TypeError('Fields must be a list or tuple'))
    #     if per_page < 1 or per_page > 200:
    #         raise (TypeError('Param per_page must be an integer >= 1 and smaller than 200'))
    #     if start_page < 1:
    #         raise (ValueError('Param start_page must be an integer >= 1'))
    #
    #     params = {'page': start_page, 'per_page': per_page}
    #     fields = ','.join(fields)
    #
    #     self._add_to_params(params=params, name='fields', value=fields)
    #     self._add_to_params(params=params, name='criteria', value=criteria)
    #     self._add_to_params(params=params, name='email', value=email)
    #     self._add_to_params(params=params, name='phone', value=phone)
    #     self._add_to_params(params=params, name='word', value=word)
    #
    #     more_pages = True
    #     while more_pages:
    #         batch: dict = self.session.get(f'{self.module_name}/search', params=params)
    #         if not batch:
    #             return
    #         if batch:
    #             more_pages = batch['info']['more_records']
    #             params['page'] += 1
    #             for record in batch['data']:
    #                 yield record
