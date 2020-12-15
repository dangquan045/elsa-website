#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import json
import logging

import attr
import requests

from .module import RecordModule
# from ..commons import APIResponseHandler

__all__ = ['LeadsModule']
logger = logging.getLogger(__name__)


@attr.s
class LeadsModule(RecordModule):
    module_name = attr.ib(default='Leads', init=False)

    def create_lead(self, records: dict = None):
        try:
            response = self._create(records=records)
            logger.info(response)
            # logger.info(APIResponseHandler(response))
            return response
        except Exception as e:
            logger.error(e)
            raise e

    def convert_lead(self, record_id: str, data):
        try:
            converting = self.session.request(method="POST",
                                              url=f"{self.module_name}/{record_id}/actions/convert",
                                              json=data)
            # logger.info(APIResponseHandler(converting))
            return converting
        except Exception as e:
            logger.error(e)
            raise e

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
        if response.status_code == 200:
            return json.loads(response.text)['data'][0]['Owner']['id']
        else:
            raise RuntimeError(f"Can not found record {record_id} on module {self.module_name}."
                               f"Cause {response.status_code} with {response.reason}")

    def update_lead_info(self, record_id: str, data):
        return self.update_record(record_id=record_id, data=data)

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
                   f"Response Error_content: The search value is not valid.")

            if isinstance(response, requests.Response):
                if response.status_code != 200:
                    logger.error(msg)
                    return None

                elif response.status_code == 200:
                    return response

            else:
                raise RuntimeError(f"Error occured when searching Converted Lead, params: {params}")

        except Exception as ex:
            raise ex

    def search_leads(self):
        raise ValueError('Unimplemented')

    @property
    def check_deleted_lead(self):
        response = self.session.request(method="GET",
                                        url=f"{self.module_name}/deleted?type=all")
        response = json.loads(response.text)['data']
        return response
