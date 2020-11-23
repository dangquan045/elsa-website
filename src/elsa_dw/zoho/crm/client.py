#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr
from .deals import DealsModule
from .leads import LeadsModule
from ..auth import OAuthenticator

__all__ = ['CRMClient']


@attr.s
class CRMClient:
    session = OAuthenticator()

    def __attrs_post_init__(self):
        self.leads = LeadsModule(session=self.session)
        self.deals = DealsModule(session=self.session)
        # self.contacts = ContactsModule(module_name='Contacts')
        # self.users = UsersModule()
        # self.settings = ModuleManagement()





