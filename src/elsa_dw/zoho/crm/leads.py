#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging

from typing import Union
import requests
import attr
from ..commons import crm_exceptions
from .module import RecordModule

__all__ = ['LeadsModule']
logger = logging.getLogger(__name__)


@attr.s
class LeadsModule(RecordModule):

    module_name = attr.ib(default='Leads')

    def __attrs_post_init__(self):
        self.field_data = dict()

    def create_lead(self, records: dict = None):
        return self._create(records=records)

    def convert_lead(self, record_id: str, owner: str, deal=None):
        data = {
            'data': [{'overwrite': True,
                      'notify_lead_owner': False,
                      'notify_new_entity_owner': False,
                      'assign_to': owner,
                      }]
        }
        if deal:
            data['Deals'] = deal

            logger.info(deal)

        converting = self.session.post(f"{self.module_name}/{record_id}/actions/convert", json=data)

        return converting

    def get_lead(self, record_id: str):
        try:
            response = self.get_single_record(record_id=record_id)
            if isinstance(response, dict):
                return response
            else:
                try:
                    res = self.search_lead(converted='both', criteria=f'crm_lead_id:equals:{record_id}')
                    for response in res:
                        if isinstance(response, dict):
                            logger.warning(crm_exceptions.GetConvertedLeadError)
                            return response
                        elif response.status_code == 204:
                            raise crm_exceptions.InvalidLeadsModuleError

                except crm_exceptions.InvalidLeadsModuleError as er:
                    raise er
        except crm_exceptions.InvalidLeadsModuleError as er:
            raise er

    def get_leads(self, fields):
        return self.get_records(fields=fields)

    def get_lead_owner(self, record_id):
        return self.get_single_record(record_id=record_id,
                                      params={'fields': 'Owner'})

    def update_lead_info(self, record_id: str):
        data = {
            'crm_lead_id': record_id,
        }
        return self._update(records=data)

    # TODO: temporary
    def set_field_value(self, key, value):
        self.field_data[key] = value

    def get_field_value(self, key):
        return self.field_data[key] if key in self.field_data else None

    def delete_leads(self, record_ids, *args, **kwargs):
        pass

    def upsert_leads(self):
        pass

    def search_lead(self,
                    fields=(),
                    start_page: int = 1,
                    per_page: int = 200,
                    converted='false',
                    criteria=None,
                    email=None,
                    phone=None,
                    word=None):
        assert any([criteria, email, phone, word]), 'Please specify search criteria'
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))
        if converted not in ['false', 'true', 'both']:
            raise (TypeError('Param converted mush be in false/true/both'))
        if per_page < 1 or per_page > 200:
            raise (TypeError('Param per_page must be an integer >= 1 and smaller than 200'))
        if start_page < 1:
            raise (ValueError('Param start_page must be an integer >= 1'))

        params = {'page': start_page, 'per_page': per_page}
        fields = ','.join(fields)

        self._add_to_params(params=params, name='fields', value=fields)
        self._add_to_params(params=params, name='criteria', value=criteria)
        self._add_to_params(params=params, name='converted', value=converted)
        self._add_to_params(params=params, name='email', value=email)
        self._add_to_params(params=params, name='phone', value=phone)
        self._add_to_params(params=params, name='word', value=word)

        more_pages = True
        while more_pages:
            batch_results: Union[dict, requests.request] = self.session.get(f'{self.module_name}/search', params=params)
            if not batch_results:
                return

            if batch_results:
                if not isinstance(batch_results, dict) and batch_results.status_code != 200:
                    logger.error(
                        crm_exceptions.CRMException(url="Lead",
                                                    status_code=batch_results.status_code,
                                                    err_message="The search value is not valid")
                    )

                    return

                if isinstance(batch_results, dict) and batch_results['info']['more_records']:
                    return batch_results

                else:
                    more_pages = batch_results['info']['more_records']
                    params['page'] += 1
                    for record in batch_results['data']:
                        yield record
