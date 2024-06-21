#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import attr
from .records import Record


@attr.s
class Contacts(Record):
    module_name = attr.ib(default="Contacts", init=False)

    def create_contact(self, data):
        return self.create_record(data=data)

    def get_contact_by_contact_id(self, record_id, fields=()):
        return self.get_single_record(record_id=record_id, fields=fields)

    def get_owner(self, record_id):
        return self.get_single_record(record_id=record_id, fields=["Owner"])

    def search_contact(self, *args, **kwargs):
        return self.search_record(*args, **kwargs)

    def delete_contact(self, record_id):
        return self.delete_record(record_id=record_id)


