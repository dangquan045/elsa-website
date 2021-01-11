#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"
__version__ = "2.0.0"

import attr
from .records import Record


@attr.s
class COQL(Record):
    module_name = attr.ib(default="coql", init=False)

    def post_query_to_crm(self, query_string):
        return self.create_record(data=query_string)


