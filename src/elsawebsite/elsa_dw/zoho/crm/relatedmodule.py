#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr

from .module import Base

__all__ = ['RelatedModule']


@attr.s
class RelatedModule(Base):
    related_module_name: str = attr.ib()

    def all(self, record_id: str, start_page=1, per_page=200):
        url = f"{self.module_name}/{record_id}/{self.related_module_name}"

        yield from self._get_records(url=url, start_page=start_page, per_page=per_page)

    def update(self, record_id: str, related_record_id: str, data):
        assert isinstance(data, dict), 'Only once related record can be updated once'

        url = f"{self.module_name}/{record_id}/{self.related_module_name}/{related_record_id}"
        return self.session.put(url=url,
                                json={
                                    'current_value': [data]
                                })['current_value'][0]
