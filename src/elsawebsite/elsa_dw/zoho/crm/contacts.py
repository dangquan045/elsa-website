#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import attr
import requests
from .module import RecordModule

__all__ = ['ContactsModule']
logger = logging.getLogger(__name__)


@attr.s
class ContactsModule(RecordModule):
    module_name = attr.ib(default='Contacts', init=False)

    def get_contact_by_contact_id(self, record_id: str, params={}, fields=()):
        """
        Returns the informations for single deal by deal id.
        """
        return self.get_single_record(record_id=record_id,
                                      params=params,
                                      fields=fields)

