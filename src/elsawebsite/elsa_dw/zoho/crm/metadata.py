#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

from urllib.parse import urlencode

import attr
import requests

from ..auth import OAuthenticator


@attr.s
class ModuleManagement:

    def __attrs_post_init__(self):
        self.session: requests.Session() = OAuthenticator()

    def get_module_list(self):
        response: dict = self.session.get(url='settings/modules')

        if response:
            return [i for i in response['modules'] if i['api_supported'] is True]
        else:
            return None

    def get_fields_list(self, module_name):
        params = {'module': module_name}
        url = 'settings/modules?' + urlencode(params)
        response: dict = self.session.get(url=url)
        if response:
            result = [
                dict(id=i['id'], label=i['field_label'], api_name=i['api_name'], max_length=i['length'],
                     read_only=i['read_only'], data_type=i['data_type'], currency=i['currency'], lookup=i['lookup'],
                     pick_list_values=i['pick_list_values']) for i in response['fields']]
        else:
            return None
        return result
