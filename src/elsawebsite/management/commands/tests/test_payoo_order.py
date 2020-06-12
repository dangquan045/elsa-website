import base64
import logging

import xmltodict
from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import PayooTweak


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        notify_data = '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPgogICAgICAgICAgICAgICAgICAgICAgICAgICA8c2hvcD4KICAgICAgICAgICAgICAgICAgICAgICAgIAkgIDx1c2VybmFtZT5FTFNBX1ZOPC91c2VybmFtZT4KICAgICAgICAgICAgICAgICAgICAgICAgIAkgIDxzaG9wX2lkPjMzMTI8L3Nob3BfaWQ+CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgPG9yZGVyX25vPjMzNjA4NTQwMDAwNzYxODg3Njg8L29yZGVyX25vPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxvcmRlcl9jYXNoX2Ftb3VudD4xOTk1MDAwPC9vcmRlcl9jYXNoX2Ftb3VudD4KICAgICAgICAgICAgICAgICAgICAgICAgICAgICA8b3JkZXJfc2hpcF9kYXRlPjE5LzA2LzIwMjA8L29yZGVyX3NoaXBfZGF0ZT4KICAgICAgICAgICAgICAgICAgICAgICAgICAgICA8b3JkZXJfc2hpcF9kYXlzPjc8L29yZGVyX3NoaXBfZGF5cz4KICAgICAgICAgICAgICAgICAgICAgICAgICAgICA8b3JkZXJfZGVzY3JpcHRpb24+TSVDMyVBMyslQzQlOTElQzYlQTFuK2glQzMlQTBuZyszMzYwODU0MDAwMDc2MTg4NzY4KzEreCtLaCVDMyVCM2EraCVFMSVCQiU4RGMrbiVDMyVCM2krdGklRTElQkElQkZuZytBbmgrRUxTQStraCVDMyVCNG5nK2dpJUUxJUJCJTlCaStoJUUxJUJBJUExbjwvb3JkZXJfZGVzY3JpcHRpb24+CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgPG5vdGlmeV91cmw+aHR0cHM6Ly9lbHNhc3BlYWsuY29tPC9ub3RpZnlfdXJsPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgPHZhbGlkaXR5X3RpbWU+MjAyMDA2MTIxMTUwNDE8L3ZhbGlkaXR5X3RpbWU+CiAgICAgICAgICAgICAgICAgICAgICAgICAgIDwvc2hvcD4KICAgICAgICAgICAgICAgICAgICAgICA8L3Nob3BzPjxTdGF0ZT5QQVlNRU5UX1JFQ0VJVkVEPC9TdGF0ZT48UGF5bWVudE1ldGhvZD5RUkNPREU8L1BheW1lbnRNZXRob2Q+PC9QYXltZW50Tm90aWZpY2F0aW9uPg==</Data><Signature>4EFFB586B843849774D396578005B2ED3954DBCBDDF5F191DC640FC18E6F076D5D880825B8EDD6C20FF7D4FD48E2D9B8426D3CBBBA110928E817CEE4EF333635</Signature><PayooSessionID>tClIr3emin61AtRc5fV/5oQmpqIDfu1IIn6IVy5w3RDzJZutJbEv4t vPZdvNSIARMjli2JM2GKFpSA8UW2mCg==</PayooSessionID><KeyFields>PaymentMethod|State|BusinessUsername|ShopID|OrderNo|OrderCashAmount|StartShippingDate|ShippingDays|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'
        result = xmltodict.parse(notify_data)

        data = result['PayooConnectionPackage']['Data']
        keyFields = result['PayooConnectionPackage']['KeyFields']
        signature = result['PayooConnectionPackage']['Signature']
        # payooSessionID = result['PayooConnectionPackage']['PayooSessionID']
        data = base64.b64decode(data).decode('utf-8')
        data = xmltodict.parse(data)
        print(data)
