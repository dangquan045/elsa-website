#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import attr
from .records import Record


@attr.s
class Deals(Record):
    module_name = attr.ib(default="Deals", init=False)

    def create_deal(self, data):
        return self.create_record(data=data)

    def get_deal_by_deal_id(self, record_id, fields=()):
        return self.get_single_record(record_id=record_id, fields=fields)

    def get_deal_owner(self, record_id):
        return self.get_single_record(record_id=record_id, fields=["Owner"])

    def update_deal_info(self, record_id, *args, **kwargs):
        return self.update_record(record_id=record_id, *args, **kwargs)

    def search_deal(self, *args, **kwargs):
        return self.search_record(*args, **kwargs)

    def delete_deal(self, record_id):
        return self.delete_record(record_id=record_id)

