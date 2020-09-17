import base64
import hashlib
import logging
import urllib

from django.conf import settings
import xmltodict
from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import PayooTweak, payment_portal


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def make_payoo_hash(self, data, keyFields):
        keyFields = keyFields.split('|')
        try:
            orderDetail = data['shops']['shop']
        except:
            orderDetail = data
        try:
            BillingCode = data['BillingCode']
        except:
            BillingCode = ''
        if BillingCode:
            try:
                strData = '%s' % settings.PAYOO_KEY
                for v in keyFields:
                    if v == 'ShopID':
                        v = 'ShopId'
                    strData += '|%s' % orderDetail[v]
            except Exception as e:
                strData = ''
            return strData
        else:
            try:
                # TODO refactor this
                orderDetail = data['shops']['shop']
                strData = '%s|%s|%s' % (
                    settings.PAYOO_KEY, data['PaymentMethod'], data['State'])
                if 'session' in orderDetail:
                    strData = '%s|%s' % (strData, orderDetail['session'])
                    del orderDetail['session']
                if 'customer' in orderDetail:
                    del orderDetail['customer']
                if 'ShippingDays' not in keyFields:
                    del orderDetail['order_ship_days']
                for k, v in orderDetail.items():
                    print(k, v)
                    if k == 'order_description':
                        v = urllib.parse.unquote(v)
                    strData += '|%s' % v
            except Exception as e:
                strData = ''
            return strData

    def make_payoo_hash2(self, data, keyFields):
        keyFields = keyFields.split('|')
        try:
            orderDetail = data['shops']['shop']
        except:
            orderDetail = data

        try:
            BillingCode = data['BillingCode']
        except:
            BillingCode = ''

        if BillingCode:
            try:
                strData = '%s' % settings.PAYOO_KEY
                for v in keyFields:
                    if v == 'ShopID':
                        v = 'ShopId'
                    strData += '|%s' % orderDetail[v]
            except Exception as e:
                strData = ''
            return strData
        else:
            try:
                orderDetail = data['shops']['shop']
                strData = '%s|%s|%s|%s' % (
                    settings.PAYOO_KEY, data['PaymentMethod'], data['State'], orderDetail['session'])
                # print('strData: ', strData)
                del orderDetail['session']
                del orderDetail['customer']
                if 'ShippingDays' not in keyFields:
                    del orderDetail['order_ship_days']
                for k, v in orderDetail.items():
                    if k == 'order_description':
                        v = urllib.parse.unquote(v)
                    strData += '|%s' % v
            except Exception as e:
                strData = ''
            return strData

    def handle(self, *args, **options):
        post_data = {'NotifyData': '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPjxzaG9wPjx1c2VybmFtZT5FTFNBX1ZOPC91c2VybmFtZT48c2hvcF9pZD4zMzEyPC9zaG9wX2lkPjxzZXNzaW9uPmJHbG1aWFJwYldWZmJXVnRZbVZ5YzJocGNGOWZNRGs0TkRNMU5UQXpNMTlmYUc5aGJtZGhiakUxT0VCbmJXRnBiQzVqYjIxZlgwbE9SbFpPWDE5SVFVNUJVMHhGV0VsVFgxOU1SVUZFWDE5T1ozVjU0YnVGYmlCTXc2b2dTRy9Eb0c1bklNT0NibDlmPC9zZXNzaW9uPjxzaG9wX3RpdGxlPkVsc2FzcGVhay52bjwvc2hvcF90aXRsZT48c2hvcF9kb21haW4+aHR0cHM6Ly9lbHNhc3BlYWsuY29tPC9zaG9wX2RvbWFpbj48c2hvcF9iYWNrX3VybD5odHRwcyUzQS8vZWxzYXNwZWFrLmNvbS9uZXctcGF5bWVudC90aGFuay15b3UvcGF5b288L3Nob3BfYmFja191cmw+PG9yZGVyX25vPjMzNjA4NTQwMDAwODg4MDE3NDE8L29yZGVyX25vPjxvcmRlcl9jYXNoX2Ftb3VudD4xNTk2MDAwPC9vcmRlcl9jYXNoX2Ftb3VudD48b3JkZXJfc2hpcF9kYXRlPjE1LzA5LzIwMjA8L29yZGVyX3NoaXBfZGF0ZT48b3JkZXJfc2hpcF9kYXlzPjA8L29yZGVyX3NoaXBfZGF5cz48b3JkZXJfZGVzY3JpcHRpb24+S2glQzMlQjNhJTIwaCVFMSVCQiU4RGMlMjBuJUMzJUIzaSUyMHRpJUUxJUJBJUJGbmclMjBBbmglMjBFTFNBJTIwa2glQzMlQjRuZyUyMGdpJUUxJUJCJTlCaSUyMGglRTElQkElQTFuPC9vcmRlcl9kZXNjcmlwdGlvbj48bm90aWZ5X3VybD5odHRwcyUzQS8vZWxzYXNwZWFrLmNvbS9ub3RpZnlfcGF5b288L25vdGlmeV91cmw+PHZhbGlkaXR5X3RpbWU+MjAyMDA5MTcwMzM1MDA8L3ZhbGlkaXR5X3RpbWU+PGN1c3RvbWVyPjxuYW1lPk5ndXnhu4VuIEzDqiBIb8Ogbmcgw4JuPC9uYW1lPjxwaG9uZT4wOTg0MzU1MDMzPC9waG9uZT48YWRkcmVzcz48L2FkZHJlc3M+PGVtYWlsPmhvYW5nYW4xNThAZ21haWwuY29tPC9lbWFpbD48L2N1c3RvbWVyPjwvc2hvcD48L3Nob3BzPjxTdGF0ZT5QQVlNRU5UX1JFQ0VJVkVEPC9TdGF0ZT48UGF5bWVudE1ldGhvZD5JTlRFUk5BVElPTkFMX0NBUkQ8L1BheW1lbnRNZXRob2Q+PC9QYXltZW50Tm90aWZpY2F0aW9uPg==</Data><Signature>76FCD9DED316B78BB824CCCD7FC6384F101E06FC71969932E918CC025C08D9ECFBA26A121DCE6004270EC042545456B25202CF57004500986FB993EE99F49141</Signature><PayooSessionID>1O4UEMOsN1XUGQ0QxdxXWwnVClJxjR/R2o+NCayG12AwgofcFhMvnWBPumpRqb9nepeHLC/B6Ku3PmVeiy4iGA==</PayooSessionID><KeyFields>PaymentMethod|State|Session|BusinessUsername|ShopID|ShopTitle|ShopDomain|ShopBackUrl|OrderNo|OrderCashAmount|StartShippingDate|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'}
        # notify_data = '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPjxzaG9wPjx1c2VybmFtZT5FTFNBX1ZOPC91c2VybmFtZT48c2hvcF9pZD4zMzEyPC9zaG9wX2lkPjxzZXNzaW9uPmJHbG1aWFJwYldWZmJXVnRZbVZ5YzJocGNGOWZNRGszT0RFeU5EQTNOMTlmU0c5aGJtZGtkVzVuYVhRdWFHNUFaMjFoYVd3dVkyOXRYMTlVUlV4V1NWOWZYMTlFUlVGTVgxOUVkVzVuWDIxMTRidVJiaUJvNGJ1Tll5QkVkWGtnZEhMRHJDQnN3NkoxSUdURG9Haz08L3Nlc3Npb24+PHNob3BfdGl0bGU+RWxzYXNwZWFrLnZuPC9zaG9wX3RpdGxlPjxzaG9wX2RvbWFpbj5odHRwczovL2Vsc2FzcGVhay5jb208L3Nob3BfZG9tYWluPjxzaG9wX2JhY2tfdXJsPmh0dHAlM0EvL2Vsc2FzcGVhay5jb20vbmV3LXBheW1lbnQvdGhhbmsteW91L3BheW9vPC9zaG9wX2JhY2tfdXJsPjxvcmRlcl9ubz4zMzYwODU0MDAwMDc2MDc4NTMwPC9vcmRlcl9ubz48b3JkZXJfY2FzaF9hbW91bnQ+MTk5NTAwMDwvb3JkZXJfY2FzaF9hbW91bnQ+PG9yZGVyX3NoaXBfZGF0ZT4xMS8wNi8yMDIwPC9vcmRlcl9zaGlwX2RhdGU+PG9yZGVyX3NoaXBfZGF5cz4wPC9vcmRlcl9zaGlwX2RheXM+PG9yZGVyX2Rlc2NyaXB0aW9uPktoJUMzJUIzYSUyMGglRTElQkIlOERjJTIwbiVDMyVCM2klMjB0aSVFMSVCQSVCRm5nJTIwQW5oJTIwRUxTQSUyMGtoJUMzJUI0bmclMjBnaSVFMSVCQiU5QmklMjBoJUUxJUJBJUExbjwvb3JkZXJfZGVzY3JpcHRpb24+PG5vdGlmeV91cmw+aHR0cHMlM0EvL2Vsc2FzcGVhay5jb20vbm90aWZ5X3BheW9vPC9ub3RpZnlfdXJsPjx2YWxpZGl0eV90aW1lPjIwMjAwNjEzMDQ1NzExPC92YWxpZGl0eV90aW1lPjxjdXN0b21lcj48bmFtZT5EdW5nX2114buRbiBo4buNYyBEdXkgdHLDrCBsw6J1IGTDoGk8L25hbWU+PHBob25lPjA5NzgxMjQwNzc8L3Bob25lPjxhZGRyZXNzPjwvYWRkcmVzcz48ZW1haWw+SG9hbmdkdW5naXQuaG5AZ21haWwuY29tPC9lbWFpbD48L2N1c3RvbWVyPjwvc2hvcD48L3Nob3BzPjxTdGF0ZT5QQVlNRU5UX1JFQ0VJVkVEPC9TdGF0ZT48UGF5bWVudE1ldGhvZD5JTlRFUk5BVElPTkFMX0NBUkQ8L1BheW1lbnRNZXRob2Q+PC9QYXltZW50Tm90aWZpY2F0aW9uPg==</Data><Signature>4AAC99AE317E05490D2C2A641E6CF61347B6EE3F69897D884B8288AC5D945E0555FA4F2B81324DC36A06069D0D8CF6C05684C1629DE4F247FA7496964DF89E7D</Signature><PayooSessionID>sYo/ZqrNWQDKwCtpSxIlmksBOozSj5KmRcSTcltYnLg7/yq5asoWM6RO92z5VaiWFRsSCq8MmkZ0mTBXm+oaVQ==</PayooSessionID><KeyFields>PaymentMethod|State|Session|BusinessUsername|ShopID|ShopTitle|ShopDomain|ShopBackUrl|OrderNo|OrderCashAmount|StartShippingDate|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'
        # notify_data = '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPgogICAgICAgICAgICAgICAgICAgICAgICAgICA8c2hvcD4KICAgICAgICAgICAgICAgICAgICAgICAgIAkgIDx1c2VybmFtZT5FTFNBX1ZOPC91c2VybmFtZT4KICAgICAgICAgICAgICAgICAgICAgICAgIAkgIDxzaG9wX2lkPjMzMTI8L3Nob3BfaWQ+CiAgICAgICAgICAgICAgICAgICAgICAgICAgICAgPG9yZGVyX25vPjMzNjA4NTQwMDAwNzYzNjQzMzE8L29yZGVyX25vPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxvcmRlcl9jYXNoX2Ftb3VudD44OTUwMDA8L29yZGVyX2Nhc2hfYW1vdW50PgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxvcmRlcl9zaGlwX2RhdGU+MTkvMDYvMjAyMDwvb3JkZXJfc2hpcF9kYXRlPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxvcmRlcl9zaGlwX2RheXM+Nzwvb3JkZXJfc2hpcF9kYXlzPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxvcmRlcl9kZXNjcmlwdGlvbj5NJUMzJUEzKyVDNCU5MSVDNiVBMW4raCVDMyVBMG5nKzMzNjA4NTQwMDAwNzYzNjQzMzErMSt4K0toJUMzJUIzYStoJUUxJUJCJThEYytuJUMzJUIzaSt0aSVFMSVCQSVCRm5nK0FuaCtFTFNBKzErbiVDNCU4M208L29yZGVyX2Rlc2NyaXB0aW9uPgogICAgICAgICAgICAgICAgICAgICAgICAgICAgIDxub3RpZnlfdXJsPmh0dHBzOi8vZWxzYXNwZWFrLmNvbS9ub3RpZnlfcGF5b288L25vdGlmeV91cmw+CiAgICAgICAgICAgICAgICAgICAgICAgICAgICA8dmFsaWRpdHlfdGltZT4yMDIwMDYxMjE4MDUwODwvdmFsaWRpdHlfdGltZT4KICAgICAgICAgICAgICAgICAgICAgICAgICAgPC9zaG9wPgogICAgICAgICAgICAgICAgICAgICAgIDwvc2hvcHM+PFN0YXRlPlBBWU1FTlRfUkVDRUlWRUQ8L1N0YXRlPjxQYXltZW50TWV0aG9kPlFSQ09ERTwvUGF5bWVudE1ldGhvZD48L1BheW1lbnROb3RpZmljYXRpb24+</Data><Signature>2DD19CC1474B62630FFC679282A93A42EC6E26B355CF130C456AD1790A64A861DB33223D9086E863DB51BD8C4CDA417DD8C13B6A13529B065C457C505A6DE91C</Signature><PayooSessionID>3xMsmMOsTWwTSBkGZUaCRYQGcp/r9T014O6akecBHkNNuv2ClRYLud14UG22IF6QsbEKzJO2JOeEK4M/YEA0VQ==</PayooSessionID><KeyFields>PaymentMethod|State|BusinessUsername|ShopID|OrderNo|OrderCashAmount|StartShippingDate|ShippingDays|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'
        notify_data = post_data['NotifyData']
        result = xmltodict.parse(notify_data)

        data = result['PayooConnectionPackage']['Data']
        keyFields = result['PayooConnectionPackage']['KeyFields']
        signature = result['PayooConnectionPackage']['Signature']
        # payooSessionID = result['PayooConnectionPackage']['PayooSessionID']
        data = base64.b64decode(data).decode('utf-8')
        data = xmltodict.parse(data)

        # dataHash = self.make_payoo_hash2(data['PaymentNotification'], keyFields)
        # print(keyFields)
        # print(dataHash)
        # 'https%3A//elsaspeak.com/notify_payoo'
        # dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)
        # print(keyFields)
        # print(dataHash)
        # payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()
        # print(payoo_checksum)
        # print(signature)
        # # 0004a1c8eb4f54e498a5566a7b2c72c5|QRCODE|PAYMENT_RECEIVED|ELSA_VN|3312|3360854000076364331|895000|19/06/2020|7|Mã+đơn+hàng+3360854000076364331+1+x+Khóa+học+nói+tiếng+Anh+ELSA+1+năm|https://elsaspeak.com/notify_payoo|20200612180508
        # # 0004a1c8eb4f54e498a5566a7b2c72c5|INTERNATIONAL_CARD|PAYMENT_RECEIVED|bGlmZXRpbWVfbWVtYmVyc2hpcF9fMDk3ODEyNDA3N19fSG9hbmdkdW5naXQuaG5AZ21haWwuY29tX19URUxWSV9fX19ERUFMX19EdW5nX2114buRbiBo4buNYyBEdXkgdHLDrCBsw6J1IGTDoGk=|ELSA_VN|3312|Elsaspeak.vn|https://elsaspeak.com|http%3A//elsaspeak.com/new-payment/thank-you/payoo|3360854000076078530|1995000|11/06/2020|Khóa học nói tiếng Anh ELSA không giới hạn|https%3A//elsaspeak.com/notify_payoo|20200613045711
        # print(signature == payoo_checksum.upper())

        try:
            if 'shops' in data['PaymentNotification']:  # pay online
                PaymentNotification = data['PaymentNotification']['shops']['shop']

                order_no = PaymentNotification['order_no']
                tx, session = payment_portal.PayooTweak.get_user_info(order_no)
                transaction_status = data['PaymentNotification']['State']
                total_amount = PaymentNotification['order_cash_amount']
                session = PaymentNotification.get('session', session)
                customer_name = PaymentNotification.get('customer', {}).get('name', '')
            else:  # pay at store
                PaymentNotification = data['PaymentNotification']

                order_no = PaymentNotification['OrderNo']
                tx, session = payment_portal.PayooTweak.get_user_info(order_no)
                transaction_status = data['PaymentNotification']['State']
                total_amount = PaymentNotification['OrderCashAmount']
                customer_name = ''
        except Exception as e:
            raise
        _ = payment_portal.PayooTweak.break_info(session)
        print(_)
        membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
        print(_type)
