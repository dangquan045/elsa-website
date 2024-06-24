#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"

import attr
from .records import Record


@attr.s
class COQL(Record):
    module_name = attr.ib(default="coql", init=False)

    def post_query_to_crm(self, query_string):
        return self.create_record(data=query_string)


