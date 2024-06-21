#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"


import attr
from .leads import Leads
from .contacts import Contacts
from .deals import Deals
from .coql import COQL
from .user import Users


@attr.s
class CRMClient:
    crm_token = attr.ib()

    # TODO: crm_token validate

    def __attrs_post_init__(self):
        self.LEADS = Leads(self.crm_token)
        self.CONTACTS = Contacts(self.crm_token)
        self.DEALS = Deals(self.crm_token)
        self.COQL = COQL(self.crm_token)
        self.USERS = Users(self.crm_token)
