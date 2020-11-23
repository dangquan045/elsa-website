#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

from typing import Generator, List, Dict

import attr
import requests

__all__ = ["Base", "RecordModule"]
STABLE_MODULES = ["Leads", "Contacts", "Deals"]


@attr.s
class Base:

    session: requests.Session = attr.ib()
    module_name = attr.ib()
    func_name = attr.ib(default=None)

    @module_name.validator
    def _module_validator(self, attribute, value):
        """Validate to make sure module_name must be a string and stable values.
        IMPORTANT: DO NOT REMOVE `attribute` agrument
        """
        if not isinstance(value, str):
            raise ValueError("module_name must be a string")
        if value not in STABLE_MODULES:
            raise ValueError(f"module_name must be in {STABLE_MODULES}")

    def __attrs_post_init__(self):
        self.results_name: str = "current_value"

    def _get_records(self,
                     url,
                     start_page: int = 1,
                     per_page: int = 200,
                     params: dict = None) -> Generator[List[Dict], None, None]:
        if per_page < 1 or per_page > 200:
            raise (TypeError('Param per_page must be an integer >= 1 and smaller than 200'))
        if start_page < 1:
            raise (ValueError('Param start_page must be an integer >= 1'))

        params = dict(params or {})
        params['page'] = start_page
        params['per_page'] = per_page

        more_pages = True
        while more_pages:
            batch: dict = self.session.get(url, params=params)
            if not batch:
                return
            if batch:
                more_pages = batch['info']['more_records']
                params['page'] += 1
                for record in batch['data']:
                    yield record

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
                'trigger': [],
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


class RecordModule(Base):

    def get_records(self, fields=(), start_page=1, per_page=200, converted='false', params=None):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))

        params = dict(params or {})
        params['converted'] = converted

        fields = ','.join(fields)
        self._add_to_params(params=params,
                            name='fields',
                            value=fields
                            )

        yield from self._get_records(url=self.module_name,
                                     start_page=start_page,
                                     per_page=per_page,
                                     params=params)

    def get_single_record(self, record_id, fields=(), params=None):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('Fields must be a list or tuple'))
        params = dict(params or {})
        fields = ','.join(fields)
        self._add_to_params(params=params,
                            name='fields',
                            value=fields
                            )

        return self.session.get(f"{self.module_name}/{record_id}", params=params)

    def _create(self, records, *args, **kwargs):
        return self._perform_operation(method='POST', records=records, *args, **kwargs)

    def _update(self, records, *args, **kwargs):
        return self._perform_operation(method='PUT', records=records, *args, **kwargs)

    def _delete(self, record_ids):
        return self._perform_operation(method='DELETE', params=dict(ids=','.join(record_ids)))

    def _search(self,
                fields=(),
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

        params = {}
        fields = ','.join(fields)
        self._add_to_params(params=params, name='fields', value=fields)
        self._add_to_params(params=params, name='criteria', value=criteria)
        self._add_to_params(params=params, name='converted', value=converted)
        self._add_to_params(params=params, name='email', value=email)
        self._add_to_params(params=params, name='phone', value=phone)
        self._add_to_params(params=params, name='word', value=word)

        return self._get_records(f'{self.module_name}/search', params=params)
