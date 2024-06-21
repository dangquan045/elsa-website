#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import re
import json
import logging
from elsawebsite import settings

import attr
import requests

STABLE_MODULES = ["Leads", "Contacts", "Deals", "Accounts"]
logger = logging.getLogger(__name__)


def content_type(response, **patterns):
    """Return name for response's content-type based on regular expression matches."""
    ct = response.headers.get('content-type', '')
    matches = (name for name, pattern in patterns.items() if re.match(pattern, ct))
    return next(matches, '')


@attr.s
class Record:
    crm_token = attr.ib()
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

    def __attrs_post_init__(self):
        self.module = settings.ZOHO_CRM_V6_BASE_URL + self.module_name.lstrip("/")
        self.headers = {"Authorization": f"Zoho-oauthtoken {self.crm_token}",
                        "Content-Type": "application/json"
                        }

    def get_single_record(self, record_id: str, fields=()):
        if not isinstance(fields, (list, tuple)):
            raise (TypeError("Fields must be a list or tuple"))

        params = {"fields": fields}
        return requests.get(url=f"{self.module}/{str(record_id)}", params=params, headers=self.headers)

    def _all_records(self, fields=(), start_page=1, per_page=200, params={}):
        if not isinstance(start_page, int) or per_page < 1 or per_page > 200:
            raise (TypeError('limit must be an integer >= 1 and smaller than 200'))
        if not isinstance(start_page, int) or start_page < 1:
            raise (ValueError('from_index must be an integer >= 1'))
        if not isinstance(fields, (list, tuple)):
            raise (TypeError('fields must be a list or tuple'))

        params = {**params, "page": start_page, "per_page": per_page, "fields": fields}

        more_pages = True
        while more_pages:
            batch = requests.get(url=self.module, params=params, headers=self.headers)
            single_response = json.loads(batch.text)
            if not batch:
                return

            more_pages = single_response["info"]["more_records"]
            params["page"] += 1
            for record in single_response["data"]:
                yield record

    def get_all_records(self, fields=(), start_page=1, per_page=200, params={}):
        yield from self._all_records(fields=fields, start_page=start_page, per_page=per_page, params=params)

    def create_record(self, data):
        if not isinstance(data, dict):
            raise TypeError(f"Insert data must be dict/json, current format {type(data)}")
        return requests.post(url=self.module, json=data, headers=self.headers)

    def update_record(self, record_id, data):
        return requests.put(url=f"{self.module}/{str(record_id)}", json=data, headers=self.headers)

    def delete_record(self, record_id):
        return requests.delete(url=f"{self.module}/{str(record_id)}", headers=self.headers)

    def search_record(self, start_page=1, per_page=200, criteria=None, email=None,
                      phone=None, word=None, fields=()):
        assert any([criteria, email, phone, word]), "Please specify search criteria"

        params = dict(page=start_page, per_page=per_page, fields=fields, criteria=criteria,
                      email=email, phone=phone, word=word)

        params = {**params, "converted": "both"} if self.module_name == "Leads" else params
        return requests.get(url=f"{self.module}/search", params=params, headers=self.headers)

    def check_deleted_lead(self):
        return requests.get(url=f"{self.module}/deleted?type=all", headers=self.headers)
