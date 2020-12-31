#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"
__version__ = "2.0.0"


import attr
from .leads import Leads
from .contacts import Contacts
from .deals import Deals
from .coql import COQL
from ...auth import token_updater


token_updater.zoho_token_updater()


@attr.s
class CRMClient:
    crm_token = attr.ib()

    # TODO: crm_token validate

    def __attrs_post_init__(self):
        self.leads = Leads(self.crm_token)
        self.contacts = Contacts(self.crm_token)
        self.deals = Deals(self.crm_token)
        self.coql = COQL(self.crm_token)
