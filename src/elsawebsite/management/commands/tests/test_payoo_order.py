import base64
import datetime
import hashlib
import urllib

import xmltodict
from django.conf import settings
from django.core.management.base import BaseCommand
from django.http import HttpRequest

from elsawebsite.payment.vietnam_payment import PayooNotify
from elsawebsite.utils import payment_portal, zoho, voucher_util, get_device


class Command(BaseCommand, PayooNotify):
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

    def re_run(self, request):
        device = get_device(request)
        try:
            notify_data = request.POST.get('NotifyData')
            result = xmltodict.parse(notify_data)

            data = result['PayooConnectionPackage']['Data']
            keyFields = result['PayooConnectionPackage']['KeyFields']
            signature = result['PayooConnectionPackage']['Signature']
            # payooSessionID = result['PayooConnectionPackage']['PayooSessionID']
            data = base64.b64decode(data).decode('utf-8')
            data = xmltodict.parse(data)

            try:
                if 'shops' in data['PaymentNotification']:  # pay online
                    PaymentNotification = data['PaymentNotification']['shops']['shop']

                    order_no = PaymentNotification['order_no']
                    crm_id, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['order_cash_amount']
                    session = PaymentNotification.get('session', session)
                    customer_name = PaymentNotification.get('customer', {}).get('name', '')
                else:  # pay at store
                    PaymentNotification = data['PaymentNotification']

                    order_no = PaymentNotification['OrderNo']
                    crm_id, session = payment_portal.PayooTweak.get_user_info(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['OrderCashAmount']
                    customer_name = ''
            except Exception as e:
                return f'[Exception] {str(e)}'

            dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)
            payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()
            print(f'[payoo_checksum] {payoo_checksum} [signature] {signature}')
            if payoo_checksum.upper() != signature:
                if data['PaymentNotification'].get('PaymentMethod') == 'QRCODE':
                    return 'NOTIFY_RECEIVED'
                return 'Invalid signature'
            print(f'[order_no] {order_no} [crm_id] {crm_id} [session] {session}')
            try:
                voucher_dict = voucher_util.get_voucher_dict(order_no)
                print(f'[voucher_dict] {voucher_dict}')
                voucher_list = voucher_util.get_voucher_list(order_no)
                print(f'[voucher_list] {voucher_list}')
            except Exception as e:
                print(str(e))
                return "get_voucher Exception"

            if transaction_status == 'PAYMENT_RECEIVED':
                vnd_amount = total_amount
                total_amount = self.convert_to_usd(total_amount, 'vnd')
                _ = payment_portal.PayooTweak.break_info(session)
                try:
                    membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                    lead_source = _[7]
                except (ValueError, IndexError):
                    return 'NOTIFY_RECEIVED'

                if not customer_name:
                    customer_name = name
                customer_country = 'VN'
                if not discount_code:
                    discount_code = 'TELVI'

                _membership_amount = total_amount
                now = datetime.datetime.now()
                formatted_date = now.strftime("%Y-%m-%d")
                month = now.strftime("%m")

                discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))
                package_dict = self.get_package_dict(membership, discount_code, 'vnd', price_reducing_code, voucher_dict)

                # self.post_to_rev_tracking(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                #                           str(membership), _membership_amount, device, phone, 'PAYOO',
                #                           formatted_date=formatted_date, month=month,
                #                           price_reducing_code=price_reducing_code, package_dict=package_dict)
                # self.post_to_gsheet(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
                #                     str(membership), _membership_amount, device, phone, 'PAYOO',
                #                     formatted_date=formatted_date, month=month,
                #                     price_reducing_code=price_reducing_code, package_dict=package_dict)
                # self.save_payment(crm_id, lead_source, 'payoo',
                #                   user_info={'name': name, 'email': customer_email, 'phone': phone,
                #                              'type': _type, 'country': customer_country},
                #                   payment_info={'data': {'data': data, 'keyFields': keyFields,
                #                                          'signature': signature}},
                #                   discount_info={'voucher': voucher_list, 'membership': membership,
                #                                  'amount': total_amount, 'currency': 'USD',
                #                                  'discount_code': discount_code,
                #                                  'price_reducing_code': price_reducing_code,
                #                                  'vnd': vnd_amount},
                #                   campaign_info={})
                # if _type == 'DEAL':
                #     zoho.update_payment_deal_on_zoho(crm_id, voucher_list, 'PAYOO')
                # else:
                #     zoho.convert_lead_to_deal(crm_id, 'Payoo', vnd_amount, customer_name, voucher_list)
                return 'xxx'
            else:
                return 'yyy'
        except Exception as e:
            return f'zzz: {str(e)}'

    def test(self, *args, **options):
        post_data = {'NotifyData': '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPjxzaG9wPjx1c2VybmFtZT5pc3NfRUxTQTwvdXNlcm5hbWU+PHNob3BfaWQ+OTMyPC9zaG9wX2lkPjxzZXNzaW9uPmIyNWxYM2xsWVhKZlkzSmxaR2wwWDE4d09ERTBOVE00TnprNFgxOW9kVzVuTG5aMVFHVnNjMkZ1YjNjdWFXOWZYMGxPUmxaT1gxOWZYMHhGUVVSZlgwaDFibWNnZEdWemRGOWZRV1ptYVd4cFlYUmw8L3Nlc3Npb24+PHNob3BfdGl0bGU+RWxzYXNwZWFrLnZuPC9zaG9wX3RpdGxlPjxzaG9wX2RvbWFpbj5odHRwczovL3dlYi1zdGFnLmVsc2Fub3cuY288L3Nob3BfZG9tYWluPjxzaG9wX2JhY2tfdXJsPmh0dHBzJTNBLy93ZWItc3RhZy5lbHNhbm93LmNvL3BheW1lbnQvbmV3LXBheW1lbnQvdGhhbmsteW91L3BheW9vPC9zaG9wX2JhY2tfdXJsPjxvcmRlcl9ubz4zMzYwODU0MDAwMjEzMzU0MTEyX3BheW9vX2RjY2I8L29yZGVyX25vPjxvcmRlcl9jYXNoX2Ftb3VudD44OTUwMDA8L29yZGVyX2Nhc2hfYW1vdW50PjxvcmRlcl9zaGlwX2RhdGU+MTQvMDcvMjAyMjwvb3JkZXJfc2hpcF9kYXRlPjxvcmRlcl9zaGlwX2RheXM+MDwvb3JkZXJfc2hpcF9kYXlzPjxvcmRlcl9kZXNjcmlwdGlvbj5LaCVDMyVCM2ElMjBoJUUxJUJCJThEYyUyMG4lQzMlQjNpJTIwdGklRTElQkElQkZuZyUyMEFuaCUyMEVMU0ElMjAxJTIwbiVDNCU4M208L29yZGVyX2Rlc2NyaXB0aW9uPjxub3RpZnlfdXJsPmh0dHBzJTNBLy93ZWItc3RhZy5lbHNhbm93LmNvL25vdGlmeV9wYXlvbzwvbm90aWZ5X3VybD48dmFsaWRpdHlfdGltZT4yMDIyMDcxNjIyMTIwMTwvdmFsaWRpdHlfdGltZT48Y3VzdG9tZXI+PG5hbWU+SHVuZyB0ZXN0PC9uYW1lPjxwaG9uZT4wODE0NTM4Nzk4PC9waG9uZT48YWRkcmVzcz48L2FkZHJlc3M+PGVtYWlsPmh1bmcudnVAZWxzYW5vdy5pbzwvZW1haWw+PC9jdXN0b21lcj48L3Nob3A+PC9zaG9wcz48U3RhdGU+UEFZTUVOVF9SRUNFSVZFRDwvU3RhdGU+PFBheW1lbnRNZXRob2Q+RV9XQUxMRVQ8L1BheW1lbnRNZXRob2Q+PC9QYXltZW50Tm90aWZpY2F0aW9uPg==</Data><Signature>5E2C2EE9A4E449550C23FD7873411C57A3C0214ECF028C3C7A88863C0D63FAA0D027022F40FE600EE7027764E8B8F169FE4F9E430CDE6E565A28D25398651402</Signature><PayooSessionID>c1RLxhPAMhjnwickrMZ4D32zVhEJiuMfL8lUuBmKrBMtERPe4hllz1T1HqxsXYb1lYjeT/CpFY4O8eb0yiCREQ==</PayooSessionID><KeyFields>PaymentMethod|State|Session|BusinessUsername|ShopID|ShopTitle|ShopDomain|ShopBackUrl|OrderNo|OrderCashAmount|StartShippingDate|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'}
        # post_data = {
        #     'NotifyData': '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPjxzaG9wPjx1c2VybmFtZT5FTFNBX1ZOPC91c2VybmFtZT48c2hvcF9pZD4zMzEyPC9zaG9wX2lkPjxzZXNzaW9uPmJHbG1aWFJwYldWZmJXVnRZbVZ5YzJocGNGOWZNRGt4TmpZeU9UVTRORjlmYTJoaGJtaG5hV0ZmYzJGdWFHbEFlV0ZvYjI4dVkyOXRYMTlXVGs5NFptOXlaRjlmUVhCeU1qSmZYMHhGUVVSZlgwVEdzTWFoYm1jZ1NHL0RvRzVuSUV0b3c2RnVhRjlmVEZBdFQxaEdUMUpFTFU1RlZ5MVZVMFZTPC9zZXNzaW9uPjxzaG9wX3RpdGxlPkVsc2FzcGVhay52bjwvc2hvcF90aXRsZT48c2hvcF9kb21haW4+aHR0cHM6Ly9lbHNhc3BlYWsuY29tPC9zaG9wX2RvbWFpbj48c2hvcF9iYWNrX3VybD5odHRwcyUzQS8vZWxzYXNwZWFrLmNvbS9wYXltZW50L25ldy1wYXltZW50L3RoYW5rLXlvdS9wYXlvbzwvc2hvcF9iYWNrX3VybD48b3JkZXJfbm8+MzM2MDg1NDAwMDE5MDc1ODA5MV9wYXlvb18xYWU1PC9vcmRlcl9ubz48b3JkZXJfY2FzaF9hbW91bnQ+MTY5NTAwMDwvb3JkZXJfY2FzaF9hbW91bnQ+PG9yZGVyX3NoaXBfZGF0ZT4yMC8wNC8yMDIyPC9vcmRlcl9zaGlwX2RhdGU+PG9yZGVyX3NoaXBfZGF5cz4wPC9vcmRlcl9zaGlwX2RheXM+PG9yZGVyX2Rlc2NyaXB0aW9uPjElMjB4JTIwS2glQzMlQjNhJTIwaCVFMSVCQiU4RGMlMjBuJUMzJUIzaSUyMHRpJUUxJUJBJUJGbmclMjBBbmglMjBFTFNBJTIwa2glQzMlQjRuZyUyMGdpJUUxJUJCJTlCaSUyMGglRTElQkElQTFuPC9vcmRlcl9kZXNjcmlwdGlvbj48bm90aWZ5X3VybD5odHRwcyUzQS8vZWxzYXNwZWFrLmNvbS9ub3RpZnlfcGF5b288L25vdGlmeV91cmw+PHZhbGlkaXR5X3RpbWU+MjAyMjA0MjIxMzExMDI8L3ZhbGlkaXR5X3RpbWU+PGN1c3RvbWVyPjxuYW1lPkTGsMahbmcgSG/DoG5nIEtow6FuaDwvbmFtZT48cGhvbmU+MDkxNjYyOTU4NDwvcGhvbmU+PGFkZHJlc3M+PC9hZGRyZXNzPjxlbWFpbD5raGFuaGdpYV9zYW5oaUB5YWhvby5jb208L2VtYWlsPjwvY3VzdG9tZXI+PC9zaG9wPjwvc2hvcHM+PFN0YXRlPlBBWU1FTlRfUkVDRUlWRUQ8L1N0YXRlPjxQYXltZW50TWV0aG9kPklOVEVSTkFUSU9OQUxfQ0FSRDwvUGF5bWVudE1ldGhvZD48L1BheW1lbnROb3RpZmljYXRpb24+</Data><Signature>A65F61BAEBD8BBC022F2C9F3F05381CA12F1B73F3C9CFCE450DC201323BF5C74D7D7644B9F7E648D134440D9FBBDE4FADD502D862AFF44B4A3DF071F61C5C75F</Signature><PayooSessionID>PNsfTjqfhlSR34Fb9iNHXE/Fwrwtn4zyQ5eZM524gNhl3jqAUjzojwUnd7R6+wpbjAsCmwK41n2S3PKDRX0sFw==</PayooSessionID><KeyFields>PaymentMethod|State|Session|BusinessUsername|ShopID|ShopTitle|ShopDomain|ShopBackUrl|OrderNo|OrderCashAmount|StartShippingDate|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'}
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
        try:
            orderDetail = data['PaymentNotification']['shops']['shop']
        except:
            orderDetail = data['PaymentNotification']
        order_ship_date = orderDetail['order_ship_date'].split('/')
        order_ship_date.reverse()
        print(''.join(order_ship_date))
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
        dataHash = PayooNotify().make_payoo_hash(data['PaymentNotification'], keyFields)
        print(dataHash)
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
        dth = '0004a1c8eb4f54e498a5566a7b2c72c5|QRCODE|PAYMENT_RECEIVED|ELSA_VN|3312|3360854000191146243_payoo_1874|1995000|19/04/2022|1 x Khóa học nói tiếng Anh ELSA không giới hạn|https://elsaspeak.com/notify_payoo|20220419153416'
        payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()
        signature = result['PayooConnectionPackage']['Signature']
        print(signature)
        print(payoo_checksum)
        print(hashlib.sha512(dth.encode()).hexdigest())
        # membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
        #     self._tweak.break_info(session)

    def handle(self, *args, **options):
        # self.test(*args, **options)
        request = HttpRequest()
        request.POST._mutable = True
        request.POST.update({'NotifyData': '<?xml version="1.0"?><PayooConnectionPackage xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"><Data>PFBheW1lbnROb3RpZmljYXRpb24+PHNob3BzPjxzaG9wPjx1c2VybmFtZT5pc3NfRUxTQTwvdXNlcm5hbWU+PHNob3BfaWQ+OTMyPC9zaG9wX2lkPjxzZXNzaW9uPmIyNWxYM2xsWVhKZlkzSmxaR2wwWDE4d09ERTBOVE00TnprNFgxOW9kVzVuTG5aMVFHVnNjMkZ1YjNjdWFXOWZYMGxPUmxaT1gxOWZYMHhGUVVSZlgwaDFibWNnZEdWemRGOWZRV1ptYVd4cFlYUmw8L3Nlc3Npb24+PHNob3BfdGl0bGU+RWxzYXNwZWFrLnZuPC9zaG9wX3RpdGxlPjxzaG9wX2RvbWFpbj5odHRwczovL3dlYi1zdGFnLmVsc2Fub3cuY288L3Nob3BfZG9tYWluPjxzaG9wX2JhY2tfdXJsPmh0dHBzJTNBLy93ZWItc3RhZy5lbHNhbm93LmNvL3BheW1lbnQvbmV3LXBheW1lbnQvdGhhbmsteW91L3BheW9vPC9zaG9wX2JhY2tfdXJsPjxvcmRlcl9ubz4zMzYwODU0MDAwMjEzMzU0MTEyX3BheW9vX2RjY2I8L29yZGVyX25vPjxvcmRlcl9jYXNoX2Ftb3VudD44OTUwMDA8L29yZGVyX2Nhc2hfYW1vdW50PjxvcmRlcl9zaGlwX2RhdGU+MTQvMDcvMjAyMjwvb3JkZXJfc2hpcF9kYXRlPjxvcmRlcl9zaGlwX2RheXM+MDwvb3JkZXJfc2hpcF9kYXlzPjxvcmRlcl9kZXNjcmlwdGlvbj5LaCVDMyVCM2ElMjBoJUUxJUJCJThEYyUyMG4lQzMlQjNpJTIwdGklRTElQkElQkZuZyUyMEFuaCUyMEVMU0ElMjAxJTIwbiVDNCU4M208L29yZGVyX2Rlc2NyaXB0aW9uPjxub3RpZnlfdXJsPmh0dHBzJTNBLy93ZWItc3RhZy5lbHNhbm93LmNvL25vdGlmeV9wYXlvbzwvbm90aWZ5X3VybD48dmFsaWRpdHlfdGltZT4yMDIyMDcxNjIyMTIwMTwvdmFsaWRpdHlfdGltZT48Y3VzdG9tZXI+PG5hbWU+SHVuZyB0ZXN0PC9uYW1lPjxwaG9uZT4wODE0NTM4Nzk4PC9waG9uZT48YWRkcmVzcz48L2FkZHJlc3M+PGVtYWlsPmh1bmcudnVAZWxzYW5vdy5pbzwvZW1haWw+PC9jdXN0b21lcj48L3Nob3A+PC9zaG9wcz48U3RhdGU+UEFZTUVOVF9SRUNFSVZFRDwvU3RhdGU+PFBheW1lbnRNZXRob2Q+RV9XQUxMRVQ8L1BheW1lbnRNZXRob2Q+PC9QYXltZW50Tm90aWZpY2F0aW9uPg==</Data><Signature>5E2C2EE9A4E449550C23FD7873411C57A3C0214ECF028C3C7A88863C0D63FAA0D027022F40FE600EE7027764E8B8F169FE4F9E430CDE6E565A28D25398651402</Signature><PayooSessionID>c1RLxhPAMhjnwickrMZ4D32zVhEJiuMfL8lUuBmKrBMtERPe4hllz1T1HqxsXYb1lYjeT/CpFY4O8eb0yiCREQ==</PayooSessionID><KeyFields>PaymentMethod|State|Session|BusinessUsername|ShopID|ShopTitle|ShopDomain|ShopBackUrl|OrderNo|OrderCashAmount|StartShippingDate|OrderDescription|NotifyUrl|PaymentExpireDate</KeyFields></PayooConnectionPackage>'}
                            )
        request.POST._mutable = False
        # print(self.re_run(request))
        print(PayooNotify().post(request))
