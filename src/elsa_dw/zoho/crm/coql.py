#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import logging
import attr
import requests
from .module import Base
logger = logging.getLogger(__name__)


class COQL(Base):

    def __init__(self, session):
        super().__init__(session, module_name='coql')

    def post_query_to_crm(self, query_string):
        return self.session.request(method="POST",
                                    url=self.module_name,
                                    json=query_string)

