#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import attr
import requests
from .records import Record


@attr.s
class Leads(Record):

    module_name = attr.ib(default="Leads", init=False)

    def create_lead(self, data):
        return self.create_record(data=data)

    def get_lead_by_lead_id(self, record_id, fields=()):
        return self.get_single_record(record_id=record_id, fields=fields)

    def get_owner(self, record_id):
        return self.get_single_record(record_id=record_id, fields=["Owner"])

    def convert_lead(self, record_id, data):
        return requests.post(url=f"{self.module}/{str(record_id)}/actions/convert", json=data, headers=self.headers)

    def update_lead_info(self, record_id, *args, **kwargs):
        return self.update_record(record_id=record_id, *args, **kwargs)

    def search_lead(self, *args, **kwargs):
        return self.search_record(*args, **kwargs)
    
    def delete_lead(self, record_id):
        return self.delete_record(record_id=record_id)



