#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import attr
import json
from .records import Record


@attr.s
class Users(Record):

    module_name = attr.ib(default="users", init=False)

    def get_user(self, record_id):
        return self.get_single_record(record_id=record_id)

    def get_user_status(self, record_id):
        response = self.get_single_record(record_id=record_id)
        if response.status_code == 200:
            response_json = json.loads(response.text)
            return response_json['users'][0]['status']
