#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

from typing import Generator, List, Dict

import attr
import requests
import json
import logging

__all__ = ["Base", "RecordModule"]
STABLE_MODULES = ["Leads", "Contacts", "Deals"]
logger = logging.getLogger(__name__)


@attr.s(repr=False)
class Base:
    session: requests.Session = attr.ib()
    module_name = attr.ib()

    @module_name.validator
    def _module_validator(self, attribute, value):
        """Validate to make sure module_name must be a string and stable values.
        IMPORTANT: DO NOT REMOVE `attribute` agrument
        """
        if not isinstance(value, str):
            raise ValueError("module_name must be a string")
        if value not in STABLE_MODULES:
            raise ValueError(f"module_name must be in {STABLE_MODULES}")

    def _get_records(self, start_page: int = 1, per_page: int = 200, params: dict = None,
                     fields=(), search_records: bool = False):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))
        if per_page < 1 or per_page > 200:
            raise (TypeError('Param per_page must be an integer >= 1 and smaller than 200'))
        if start_page < 1:
            raise (ValueError('Param start_page must be an integer >= 1'))

        url = self.module_name if not search_records else self.module_name + '/search'
        params = dict(params or {})
        params['page'] = start_page
        params['per_page'] = per_page
        fields = ','.join(fields)
        self._add_to_params(params=params, name='fields', value=fields)

        try:
            more_pages = True
            while more_pages:
                batch_response = self.session.request(method="GET", url=url, params=params)
                single_response = json.loads(batch_response.text)
                msg = (f"Error occurred for {self.module_name}. "
                       f"Error Code: {batch_response.status_code}. "
                       f"Response Error_content: The search value is not valid")
                try:
                    if batch_response.status_code != 200 or not single_response:
                        logger.error(msg)
                        return

                    if batch_response.status_code == 200:
                        if not isinstance(single_response, dict):
                            logger.error(msg)
                            return

                        if isinstance(single_response, dict):
                            if not single_response['info']['more_records']:
                                yield single_response
                            else:
                                more_pages = single_response['info']['more_records']
                                params['page'] += 1
                                for record in single_response['data']:
                                    yield record
                    else:
                        raise RuntimeError(f"Error occured when searching Converted Lead, params: {params}")

                except Exception as ex:
                    raise ex

        except Exception as er:
            logger.error(er)
            raise er

    @staticmethod
    def _add_to_params(params, name: str, value: [str, int, float]) -> Dict:
        if value:
            params[name] = value

    def _perform_operation(self, method=None, records=None, params=None):
        is_single: bool = not isinstance(records, list) and records is not None
        records = records if is_single else [records]
        if records is not None:
            data = {
                'current_value': records,
                # 'trigger': [],
            }
            """
            If "trigger" is not mentioned, the workflow, approvals and blueprints related to the API will get executed.
            Enter the trigger value as [] to not execute the workflow.
            """
            results = self.session.request(method=method,
                                           url=self.module_name,
                                           json=data['current_value'],
                                           params=params)

            return results

    def _create(self, records, *args, **kwargs):
        return self._perform_operation(method='POST', records=records, *args, **kwargs)

    def _update(self, records, *args, **kwargs):
        return self._perform_operation(method='PUT', records=records, *args, **kwargs)

    def _delete(self, record_ids):
        return self._perform_operation(method='DELETE', params=dict(ids=','.join(record_ids)))


class RecordModule(Base):

    def get_single_record(self, record_id: str, params={}, fields=()):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))
        params = dict(params or {})
        fields = ','.join(fields)
        self._add_to_params(params=params, name='fields', value=fields)

        return self.session.request(method="GET",
                                    url=f"{self.module_name}/{record_id}",
                                    params=params)

    def get_multiple_records(self, fields=(), start_page=1, per_page=200):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))

        yield from self._get_records(start_page=start_page,
                                     per_page=per_page,
                                     fields=fields)

    def update_record(self, record_id, data):
        return self.session.request(method="PUT",
                                    url=f"{self.module_name}/{record_id}",
                                    json=data
                                    )

    # def search_record(self, start_page: int = 1, per_page: int = 200, criteria=None, email=None, phone=None, word=None,
    #                   converted=None, fields=()):
    #     assert any([criteria, email, phone, word]), 'Please specify search criteria'
    #
    #     if converted not in ['false', 'true', 'both']:
    #         raise (TypeError('Param converted mush be in false/true/both'))
    #
    #     params = {}
    #     self._add_to_params(params=params, name='criteria', value=criteria)
    #     self._add_to_params(params=params, name='converted', value=converted)
    #     self._add_to_params(params=params, name='email', value=email)
    #     self._add_to_params(params=params, name='phone', value=phone)
    #     self._add_to_params(params=params, name='word', value=word)
    #
    #     yield self._get_records(start_page=start_page, per_page=per_page, params=params,
    #                                  fields=fields, search_records=True)

        # try:
        #     more_pages = True
        #     while more_pages:
        #         batch_response = self.request(method="GET", url=f'{self.module_name}/search', params=params)
        #         response = json.loads(batch_response.text)
        #         msg = (f"Error occurred for {self.module_name}. "
        #                f"Error Code: {batch_response.status_code}. "
        #                f"Response Error_content: The search value is not valid")
        #         try:
        #             if batch_response.status_code != 200 or not response:
        #                 logger.error(msg)
        #                 return
        #
        #             if batch_response.status_code == 200:
        #                 if not isinstance(response, dict):
        #                     logger.error(f"Error occurred for {self.module_name}. "
        #                                  f"Error Code: {batch_response.status_code}. "
        #                                  f"Response Error_content: The search value is not valid")
        #                     return
        #
        #                 if isinstance(response, dict):
        #                     if not response['info']['more_records']:
        #                         yield response
        #
        #                     else:
        #                         more_pages = response['info']['more_records']
        #                         params['page'] += 1
        #                         for record in response['data']:
        #                             yield record
        #
        #             else:
        #                 raise RuntimeError(f"Error occured when searching Converted Lead, params: {params}")
        #
        #         except Exception as ex:
        #             raise ex
        # except Exception as er:
        #     raise er
