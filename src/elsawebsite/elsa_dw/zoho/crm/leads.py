#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import json
import attr
import requests

from .module import RecordModule

__all__ = ['LeadsModule']
logger = logging.getLogger(__name__)


@attr.s
class LeadsModule(RecordModule):
    module_name = attr.ib(default='Leads', init=False)

    def create_lead(self, records: dict = None):
        return self._create(records=records)

    def convert_lead(self, record_id: str, owner: str, deal=None):
        # TODO: Need to test
        data = {
            'data': [{'overwrite': True,
                      'notify_lead_owner': False,
                      'notify_new_entity_owner': False,
                      'assign_to': owner,
                      }]
        }
        if deal:
            data['Deals'] = deal

        converting = requests.post(f"{self.module_name}/{record_id}/actions/convert", json=data)

        return converting

    def get_lead_by_lead_id(self, record_id: str, params={}, fields=()):
        """
        Returns the informations for single lead by lead id.
        """
        return self.get_single_record(record_id=record_id,
                                      params=params,
                                      fields=fields)

    def get_lead_owner(self, record_id):
        response = self.get_single_record(record_id=record_id,
                                          params={'fields': 'Owner'})
        return json.loads(response.text)['data'][0]['Owner']['id']

    def update_lead_info(self, record_id: str):
        data = {
            'crm_lead_id': record_id,
        }
        return self._update(records=data)

    def search_lead(self, start_page: int = 1, per_page: int = 200, criteria=None, email=None, phone=None, word=None,
                    converted=None, fields=()):
        assert any([criteria, email, phone, word]), 'Please specify search criteria'

        if converted not in ['false', 'true', 'both']:
            raise (TypeError('Param converted mush be in false/true/both'))

        params = {'page': start_page, 'per_page': per_page}
        self._add_to_params(params=params, name='fields', value=fields)
        self._add_to_params(params=params, name='criteria', value=criteria)
        self._add_to_params(params=params, name='converted', value=converted)
        self._add_to_params(params=params, name='email', value=email)
        self._add_to_params(params=params, name='phone', value=phone)
        self._add_to_params(params=params, name='word', value=word)

        try:
            response = self.session.request(method="GET",
                                            url=f'{self.module_name}/search',
                                            params=params)
            msg = (f"Error occurred for {self.module_name}. "
                   f"Error Code: {response.status_code}. "
                   f"Response Error_content: The search value is not valid")

            if isinstance(response, requests.Response):
                if response.status_code != 200:
                    logger.error(msg)
                    return

                elif response.status_code == 200:
                    return response

            else:
                raise RuntimeError(f"Error occured when searching Converted Lead, params: {params}")

        except Exception as ex:
            raise ex

    def search_leads(self):
        raise ValueError('Unimplemented')

        # fields = (), start_page: int = 1, per_page: int = 200, converted = 'false',
        # criteria = None, email = None, phone = None, word = None
        # assert any([criteria, email, phone, word]), 'Please specify search criteria'
        # if not isinstance(fields, (list, tuple)):
        #     raise (TypeError('Fields must be a list or tuple'))
        # if converted not in ['false', 'true', 'both']:
        #     raise (TypeError('Param converted mush be in false/true/both'))
        # if per_page < 1 or per_page > 200:
        #     raise (TypeError('Param per_page must be an integer >= 1 and smaller than 200'))
        # if start_page < 1:
        #     raise (ValueError('Param start_page must be an integer >= 1'))
        #

        # fields = ','.join(fields)
        #

        #
        # try:
        #     more_pages = True
        #     while more_pages:
        #         batch_results = requests.get(f'{self.module_name}/search', params=params)
        #         if not batch_results:
        #             return
        #
        #         if batch_results:
        #             if not isinstance(batch_results, dict) and batch_results.status_code != 200:
        #                 logger.error(
        #                     crm_exceptions.CRMException(url="Lead",
        #                                                 status_code=batch_results.status_code,
        #                                                 err_message="The search value is not valid")
        #                 )
        #
        #                 return
        #
        #             if isinstance(batch_results, dict) and batch_results['info']['more_records']:
        #                 return batch_results
        #
        #             else:
        #                 more_pages = batch_results['info']['more_records']
        #                 params['page'] += 1
        #                 for record in batch_results['data']:
        #                     yield record
        #
        # except Exception as er:
        #     raise er
