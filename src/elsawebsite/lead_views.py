# """
# This is dedicated for providing payment pages for submitted user
# It is expected to using only NewPayment views (and its child views) and remove others views
# """
# import datetime
# import json
# import logging
# import random
# import time
# from urllib import parse
# from urllib.parse import urlparse
#
# import requests
# import urllib
# import hashlib
# import uuid
# import base64
# import re
#
# from django.utils.http import is_safe_url
# from django.views import View
# from django.shortcuts import (redirect, render)
# from django.http import (HttpResponse, HttpResponseRedirect, JsonResponse, HttpResponseBadRequest)
#
# from django.utils import timezone
# from django.conf import settings
# from django.views.decorators.http import require_GET
#
# from api.views_fundiin import CreateOrder
# from api.models import ChatbotLead, OrderVAT, Subscription
# from api.views import PhoneVerification, PhoneVerificationExternalVoucher
# from combo.models import Combo
# from discount.models import DiscountCodeRestriction, GotitDiscountCode, SodexotDiscountCode
# from elsawebsite.discount_plan import DiscountSecond, DiscountFirst, PACKAGES
# from elsawebsite.landing_views import LandingPageDiscount
# from elsawebsite.utils.currency_format import two_decimal_number
# from elsawebsite.utils.throttling import real_ip
# from zohoelsa.models import Leads, LeadsGlobal
# # from discount.models import DiscountCode
# from .baseviews import BaseLeadView, BaseView, BaseLead, MultiMembership
# from .utils import zoho, payment_portal, gsheet
# from helper import profile as pf
# from elsawebsite.utils import ELSA_INFO, get_ip, get_device
# from .utils.affiliate_tracking import Affiliate
# from elsawebsite.utils.zoho_helpers import email_validator, check_phone
# from .utils.gotit_api import GotItAPI
# from .utils.sodexo_api import SodexoAPI
#
# DEFAULT_PREFIX = 'TELVI'
#
#
# class TestLog:
#     def info(self, msg):
#         print(msg)
#
#
# logger = logging.getLogger(__name__)
#
#
# # log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
# #                                                                         pre_message='Visiting cookie log on pre-payment view',
# #                                                                         pos_message='Useful for tracking user')
#
# def membership_validator(view, req):
#     def _membership_validate():
#         if req.method == 'GET':
#             membership = req.GET.get('membership')
#             if membership is not None:
#                 memberships = MultiMembership.break_memberships(membership)
#                 for key in memberships:
#                     if key not in PACKAGES:
#                         logger.warning(f'400 wrong membership! {membership}')
#                         return False
#                 return True
#         elif req.method == 'POST':
#             membership = req.POST.get('membership')
#             memberships = MultiMembership.break_memberships(membership)
#             if membership is not None:
#                 for key in memberships:
#                     if key not in PACKAGES:
#                         logger.warning(f'400 wrong membership! {membership}')
#                         return False
#                 return True
#         return False
#
#     if not _membership_validate():
#         return HttpResponse('wrong membership!', status=400)
#
#
# validate_membership_decorator = pf.create_validation_decorator_for_class(membership_validator,
#                                                                          HttpResponse('Invalidated', status=400))
#
#
# # @log_cookie_all_view_function
# class NewPayment(BaseLeadView):
#     add_payoo_param = False
#     allow_paypal = False
#
#     def handle_registration_form(self, request):
#         return self.handle_registration_form_v2(request)
#
#
# # @log_cookie_all_view_function
# class NewPaymentSendo(NewPayment):
#     """
#         For boosting revenue
#     """
#     allow_paypal = False
#     not_allow_cod = True
#
#
# # @log_cookie_all_view_function
# class NewPaymentSubscription(NewPayment):
#     not_allow_cod = True
#     allow_paypal = False
#
#
# # @log_cookie_all_view_function
# class NewPaymentDiscount(NewPayment):
#     not_allow_cod = True
#     allow_paypal = False
#     tracking_lead = False
#
#
# # @log_cookie_all_view_function
# class NewPaymentVNAffiliate(NewPayment):
#     """
#         Remove paypal: money does not go to VN account
#     """
#     lead_source_default = 'Affiliate'
#     prefix_default = 'INFVN'
#     allow_paypal = False
#     tracking_lead = False
#     not_allow_cod = settings.AFFILIATE_NOT_ALLOW_COD
#     if settings.ELSA_STAGE != 'production':
#         allow_paypal = True
#
#
# # @log_cookie_all_view_function
# class PaymentNonCOD(NewPayment):
#     not_allow_cod = True
#     allow_paypal = False
#
#
# class DiscountAPI(BaseLeadView):
#     http_method_names = ['post']
#     gen_payment_params = False
#     default_currency = 'vnd'
#     payment_method = 'payoo'
#
#     def update_crm(self, data):
#         data['crm_amount'] = data['new_price']
#         _dict_tmp = data.get('dict_package_price_data', {})
#         data['amount_dict'] = {}
#         if data['currency'].lower() != 'vnd':
#             if data['currency'].lower() == 'thb':
#                 _ratio = 631.16
#             else:
#                 _ratio = self.get_cc_ration(data['currency'], 'VND')
#             data['crm_amount'] = int(data['new_price'] * _ratio)
#             data['amount_dict'] = {name: int(_dict_tmp[name][1] * _ratio) for name in _dict_tmp}
#         else:
#             data['amount_dict'] = {name: int(round(_dict_tmp[name][1], -3)) for name in _dict_tmp}
#
#         if data['type'] == 'LEAD':
#             self.update_crm_lead(data)
#         else:
#             self.update_crm_deal(data)
#
#     @staticmethod
#     def update_crm_deal(data):
#         # update lead to database
#         # zoho.update_crm_field_deal(data['crm_id'], 'Discount_Code', data['voucher'])
#         zoho.update_crm_fields(data['crm_id'],  # WEB-813
#                                {
#                                    'Discount_Code': data['voucher'],
#                                    'Amount': int(data['crm_amount']),
#                                    'amount_dict': data['amount_dict'],
#                                    'quantity_package': data['membership'],
#                                    'combo_id': data.get('combo', ''),
#                                    'combo_name': data.get('combo_name', ''),
#                                    'package_payment': data['membership'],
#                                },
#                                _type="DEAL")
#
#     @staticmethod
#     def update_crm_lead(data):
#         # update lead to database
#         try:
#             # lead = Leads.objects.get(CRMID=data['crm_id'])
#             # lead.discount_code = data['voucher']
#             # lead.save()
#             Leads.objects.filter(CRMID=data['crm_id']).update(discount_code=data['voucher'])
#         except Exception as e:
#             logger.exception('update lead utm_source database fail')
#         # zoho.update_crm_field_lead(data['crm_id'], 'Discount_Code', data['voucher'])
#         zoho.update_crm_fields(data['crm_id'],  # WEB-813
#                                {
#                                    'Discount_Code': data['voucher'],
#                                    'Amount': int(data['crm_amount']),
#                                    'Lead_Source': data['lead_source'],
#                                    'Package': data['membership'],
#                                    'Discount_Code_Selling_Price': data['discount_code'],
#                                    'amount_dict': data['amount_dict'],
#                                    'quantity_package': data['membership'],
#                                    'combo_id': data.get('combo', ''),
#                                    'combo_name': data.get('combo_name', ''),
#                                    'package_payment': data['membership'],
#                                },
#                                _type="LEAD")
#
#     def check_first_price_combo(self, data):
#         if data['combo']:
#             combo = Combo.get_combo_by_id(data['combo'])
#             if combo:
#                 order_description, amount_order = combo.get_total_info()
#                 if amount_order:
#                     if not data['price'] or (data['price'] and data['price'] < amount_order):
#                         data['price'] = amount_order
#                     data['combo_obj'] = combo
#                     data['combo_name'] = combo.combo_name
#                     return order_description
#         return False
#
#     def check_first_price(self, data):
#         """
#         check price value in data, update it if it empty
#         :param data: Dictionary object (mutable)
#         :return:
#         """
#         discount_first = DiscountFirst(data['discount_code'], data['currency'])
#         price = discount_first.check_price(data['price'], data['membership'])
#         if price:
#             data['price'] = price
#             return discount_first.get(data['membership'])['order_description']
#         return False
#
#     @staticmethod
#     def bad_price_response():
#         logger.debug(f'Discount Post :: Bad price')
#         return {
#             'status': 'Bad Request',
#             'is_valid': False,
#             'message': 'Bad price'
#         }
#
#     @staticmethod
#     def code_non_exist_response():
#         logger.debug(f'Discount Post :: Non-existed code')
#         return {
#             'status': 'Bad Request',
#             'is_valid': False,
#             'message': 'Non-existed code'
#         }
#
#     @staticmethod
#     def checked_response(reason):
#         logger.debug(f'Discount Post :: {reason}')
#         return {
#             'status': 'Bad Request',
#             'is_valid': False,
#             'message': reason
#         }
#
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         print(f'generate_payment_params {data}')
#         if 'check_external_vouchers' not in data:
#             data['check_external_vouchers'] = []
#         payoo_params = {}
#         momo_url = {}
#         payoo_qr = {}
#         shopee_qr = {}
#         shopee = {}
#         # if self.gen_payment_params or is_valid:
#         # refactor for gotit voucher - remove gen payment param from check discount - gen only with pay button
#         if self.gen_payment_params:
#             # or if method is not payoo (default) - that means you chose method
#             if data['method'] == 'payoo':
#                 payoo_params = payment_portal.generate_payoo_params(new_price, order_description, data['membership'],
#                                                                     data['name'], data['phone'], data['email'], data['crm_id'],
#                                                                     data['discount_code'],
#                                                                     price_reducing_code=data['voucher'], data_type=data['type'],
#                                                                     lead_source=data['lead_source'],
#                                                                     check_external_vouchers=data['check_external_vouchers'],
#                                                                     domain=data.get('domain', settings.DOMAIN),
#                                                                     combo=data.get('combo'),
#                                                                     )
#             if data['method'] == 'qr-code' or data['method'] == 'qr':
#                 payoo_qr = {
#                     'payoo_qr': payment_portal.generate_payoo_qr(new_price,
#                                                                  order_description, data["membership"], data['name'],
#                                                                  data['phone'],
#                                                                  data['email'], data['crm_id'], data['discount_code'],
#                                                                  data_type=data['type'],
#                                                                  lead_source=data['lead_source'],
#                                                                  price_reducing_code=data['voucher'],
#                                                                  check_external_vouchers=data['check_external_vouchers'],
#                                                                  combo=data.get('combo'),
#                                                                  )
#                 }
#             if data['method'] == 'momo':
#                 momo_url = {
#                     'momo_url': payment_portal.generate_momo_url(data['crm_id'], data['membership'], new_price, order_description,
#                                                                  data['discount_code'], data['email'], data['phone'],
#                                                                  data['name'],
#                                                                  data['type'], price_reducing_code=data['voucher'],
#                                                                  lead_source=data['lead_source'],
#                                                                  check_external_vouchers=data['check_external_vouchers'],
#                                                                  combo=data.get('combo'),
#                                                                  )
#                 }
#             if data['method'] == 'shopee-qr':
#                 shopee_qr = {
#                     data['method']: payment_portal.generate_shopee_qr(data['crm_id'], data['membership'], new_price, order_description,
#                                                                       data['discount_code'], data['email'], data['phone'],
#                                                                       data['name'],
#                                                                       data['type'], price_reducing_code=data['voucher'],
#                                                                       lead_source=data['lead_source'],
#                                                                       check_external_vouchers=data['check_external_vouchers'],
#                                                                       combo=data.get('combo'),
#                                                                       )
#                 }
#             if data['method'] == 'shopee-mobile':
#                 shopee = {
#                     data['method']: payment_portal.generate_shopee_mobile(data['crm_id'], data['membership'], new_price, order_description,
#                                                                           data['discount_code'], data['email'], data['phone'],
#                                                                           data['name'],
#                                                                           data['type'], price_reducing_code=data['voucher'],
#                                                                           lead_source=data['lead_source'],
#                                                                           check_external_vouchers=data['check_external_vouchers'],
#                                                                           combo=data.get('combo'),
#                                                                           )
#                 }
#             self.mark_using_unique_internal_voucher(data['voucher'])
#             self.mark_using_external_vouchers(email=data['email'], external_vouchers=data['check_external_vouchers'])
#         return {
#             **payoo_params,
#             **momo_url,
#             **payoo_qr,
#             **shopee_qr,
#             **shopee,
#         }
#
#     def mark_using_unique_internal_voucher(self, price_reducing_code):
#         try:
#             if price_reducing_code:
#                 DiscountSecond(price_reducing_code).start_using_unique_code()
#         except:
#             logger.exception(f'mark_using_unique_internal_voucher {price_reducing_code}')
#
#     @staticmethod
#     def check_restriction(restriction, data):
#         """
#         Check if data pass the retriction
#         :param restriction: restriction model's object
#         :param data: post data
#         :return: is_pass <boolean>, reason <string>
#         """
#         allow = restriction.allow
#         if 'email' in allow:
#             if 'email' not in data:
#                 return False, 'Missing email'
#             gsheet_urls = allow['email']
#             for gsheet_url in gsheet_urls:
#                 if gsheet.is_exist(data['email'], gsheet_url):
#                     return True, ''
#         return False, allow.get('message', 'Your email is not valid')
#
#     def get_new_price(self, discount_second, data):
#         return discount_second.price(data['discount_code'], data['currency'], data['membership'])
#
#     def check_external_vouchers(self, vouchers, crm_id):
#         print(f'check_external_vouchers(vouchers={vouchers}, crm_id={crm_id})')
#         """
#         :param vouchers: [{ provider: 'gotit', vouchers: ['voucher1'], total_amount: 0 }]
#         :param crm_id
#         :returns: check if voucher is using by an user -> if not, call provider API
#         [{
#             'provider': 'gotit',
#             'vouchers': [
#                 {
#                     'voucher': 'voucher1',
#                     'amount': 0,
#                     'currency': 'vnd',
#                     'valid': True  # not using, not used
#                 }
#             ],
#             'total_amount': 0,
#             'valid_vouchers_str': 'GOT_IT_VOUCHER1,GOT_IT_VOUCHER2'
#         }]
#         """
#         output = []
#         for val in vouchers:
#             if val['provider'] == 'gotit':
#                 reformat_vouchers = []
#                 valid_vouchers = []
#                 total_amount = 0
#                 for voucher in val['vouchers']:
#                     if len(voucher) > 0:
#                         _voucher = {
#                             'voucher': voucher,
#                             'amount': 0,
#                             'currency': 'vnd',
#                             'valid': False
#                         }
#                         used, using = GotitDiscountCode.is_used(voucher)
#                         if not used and not using:
#                             _voucher = GotItAPI.check_voucher(voucher)
#                         reformat_vouchers.append(_voucher)
#                         if _voucher['valid']:
#                             total_amount += _voucher['amount']
#                             valid_vouchers.append(voucher)
#                 output.append({
#                     "provider": val['provider'],
#                     "vouchers": reformat_vouchers,
#                     "valid_vouchers_str": ",".join(valid_vouchers),
#                     "total_amount": total_amount,
#                 })
#             elif val['provider'] == 'sodexo':
#                 checking_vouchers = []
#                 for voucher in val['vouchers']:
#                     if len(voucher) > 0:
#                         used, using = SodexotDiscountCode.is_used(voucher)
#                         print(voucher, used, using)
#                         if not used and not using:
#                             checking_vouchers.append(voucher)
#                 checked = SodexoAPI.check_vouchers(checking_vouchers, crm_id)
#                 output.append(checked)
#         return output
#
#     def mark_using_external_vouchers(self, email, external_vouchers):
#         for val in external_vouchers:
#             if val['provider'] == 'gotit' and len(val['vouchers']) > 0:
#                 for data in val['vouchers']:
#                     if data['valid']:
#                         GotitDiscountCode.new(code=data['voucher'], user_id=email)
#             elif val['provider'] == 'sodexo' and len(val['vouchers']) > 0:
#                 for data in val['vouchers']:
#                     if data['valid']:
#                         SodexotDiscountCode.new(code=data['voucher'], user_id=email)
#
#     def handle(self, data):
#         if data['combo']:
#             order_description = self.check_first_price_combo(data)
#         else:
#             order_description = self.check_first_price(data)
#         if not order_description:
#             return self.bad_price_response()
#         data['check_external_vouchers'] = self.check_external_vouchers(data['external_vouchers'], data['crm_id'])
#         print(f'check_external_vouchers: {data["check_external_vouchers"]}')
#         sum_amount_external_vouchers = sum([obj['total_amount'] for obj in data['check_external_vouchers']])
#
#         discount_second = None
#         # TODO: allow second discount on combo (calculate reducing money on each product)
#         if data['voucher'] and not data['combo']:
#             discount_second = DiscountSecond(data['voucher'])
#             # TODO: correct message for using/used code
#             if not discount_second.code:
#                 data['voucher'] = ''  # avoid passing invalid data to post-payment process
#                 if data['crm_id']:
#                     data['new_price'] = data['price']
#                     self.update_crm(data)
#                 return {
#                     'check_external_vouchers': data['check_external_vouchers'],
#                     **self.code_non_exist_response(),
#                     **self.generate_payment_params(False, data['price'], order_description, data),
#                 }
#             try:
#                 restriction = DiscountCodeRestriction.get(data['voucher'])
#                 if restriction:
#                     is_pass, reason = self.check_restriction(restriction, data)
#                     if not is_pass:
#                         return self.checked_response(reason)
#             except:
#                 logger.exception('Check discount restriction')
#         try:
#             can_apply, is_valid, new_price, message = False, False, data['price'], 'Non-existed code'
#             # (can_apply, is_valid, message) is for checking discount_second only
#             if discount_second:
#                 can_apply = discount_second.code.can_apply(data['method'])  # if not -> go to exception
#                 is_valid = discount_second.code.is_valid(data['discount_code'], data['currency'], data['lead_source'])
#                 # new_price = self.get_new_price(discount_second, data)
#
#                 memberships, dict_package_price_data = self.get_amount_second_discount_multi(data["membership"],
#                                                                                              discount_second=discount_second,
#                                                                                              discount_code=data['discount_code'],
#                                                                                              currency=data['currency'],
#                                                                                              method=data['method'],
#                                                                                              )
#                 _order_description, new_price = self.get_total_info(memberships, dict_package_price_data)
#                 if is_valid and data['crm_id']:
#                     # do not count external voucher reducing amount
#                     data['new_price'] = new_price  # note: keep internal reducing only for later step
#                     data['dict_package_price_data'] = dict_package_price_data
#                     self.update_crm(data)
#                 if not (can_apply and is_valid):  # this code will not run (go to exception instead)
#                     data['voucher'] = ''  # avoid passing invalid data to post-payment process
#             if new_price == 0 and data['membership'] in PACKAGES:  # free voucher
#                 # send sms data['phone']
#                 # TODO: support combo and multiple membership
#                 signature = PhoneVerification.send_code(data['phone'], data['voucher'], data['membership'])
#
#                 return {
#                     'status': 'OK',
#                     'free_voucher': {
#                         'signature': signature,
#                         'phone': data['phone'],
#                         'membership': data['membership'],
#                     },
#                     'can_apply': can_apply,
#                     'is_valid': is_valid,
#                     'new_price': new_price,
#                     'message': is_valid if is_valid else message,
#                 }
#             elif new_price <= sum_amount_external_vouchers and data['membership'] in PACKAGES:
#                 # TODO: support combo and multiple membership
#                 obj = data
#                 obj['price_reducing_code'] = data['voucher']
#                 obj.pop('voucher', None)
#                 signature = PhoneVerificationExternalVoucher.send_sms_code(**data)
#
#                 return {
#                     'status': 'OK',
#                     'free_voucher': {
#                         'signature': signature,
#                         'phone': data['phone'],
#                         'membership': data['membership'],
#                         'external': True
#                     },
#                     'can_apply': can_apply,
#                     'is_valid': is_valid,
#                     'new_price': new_price,
#                     'message': is_valid if is_valid else message,
#                 }
#             else:
#                 return {
#                     'check_external_vouchers': data['check_external_vouchers'],
#                     'status': 'OK',
#                     'can_apply': can_apply,
#                     'is_valid': is_valid,
#                     'new_price': new_price,
#                     'actual_amount': new_price - sum_amount_external_vouchers,
#                     'message': is_valid if is_valid else message,
#                     **self.generate_payment_params(is_valid, new_price, order_description, data)
#                 }
#         except ValueError as e:
#             data['voucher'] = ''  # avoid passing invalid data to post-payment process
#             logger.debug(f'Discount Post :: Invalid code: {str(e)}')
#             if data['crm_id']:
#                 data['new_price'] = data['price']
#                 self.update_crm(data)
#             return {
#                 'check_external_vouchers': data['check_external_vouchers'],
#                 'status': 'OK',
#                 'is_valid': False,
#                 'message': str(e),
#                 **self.generate_payment_params(False, data['price'], order_description, data)
#             }
#
#     def get_data(self, data_dict, request):
#         parsed_url = urlparse(request.META.get('HTTP_REFERER', 'Direct'))
#         data = {
#             'voucher': data_dict.get('voucher', ''),
#             'discount_code': data_dict.get('discount_code', ''),
#             'lead_source': data_dict.get('lead_source', ''),
#             'membership': data_dict.get('membership') or 'lifetime_membership',
#             'price': int(float(data_dict.get('price', 0))),
#             'name': data_dict.get('name', ''),
#             'email': data_dict.get('email', ''),
#             'phone': data_dict.get('phone', ''),
#             'currency': data_dict.get('currency', self.default_currency).lower(),
#             'crm_id': data_dict.get('crm_id', ''),
#             'type': data_dict.get('type', 'LEAD'),
#             'method': data_dict.get('method', '') or self.payment_method,
#             'order_no': data_dict.get('order_no', ''),
#             'session_token': data_dict.get('session_token', ''),
#             'pay_with_account': data_dict.get('pay_with_account', ''),
#             'web_tracking_lead_source': data_dict.get('web_tracking_lead_source', data_dict.get('lead_source', '')),
#             'query_dict': self.get_query_dict(request),
#             'cookie': request.COOKIES,
#             'user_ip': real_ip(request),
#             'device': get_device(request),
#             'external_vouchers': [],
#             'domain': f'{parsed_url.scheme}://{parsed_url.netloc}',
#             'combo': int(data_dict.get('combo', 0)),
#         }
#         if data_dict.getlist('external_vouchers[]'):
#             external_vouchers = data_dict.getlist('external_vouchers[]', [])
#             if len(external_vouchers) > 0 and len(external_vouchers[0]) > 0:
#                 data['external_vouchers'].append({
#                     'provider': data_dict.get('external_provider', 'gotit'),
#                     'vouchers': external_vouchers,
#                     'total_amount': 0,
#                 })
#         return data
#
#     def post(self, request):
#         data = self.get_data(request.POST, request)
#         print(f"data={data}")
#         memberships = MultiMembership.break_memberships(data['membership'])
#         for key in memberships:
#             if key not in PACKAGES:
#                 logger.warning(f'400 wrong membership! {data["membership"]}')
#                 return HttpResponse('Invalidated', status=400)  # using word Invalidated to warn hacker, no need detail
#         return JsonResponse(self.handle(data))
#
#
# class DiscountMultiAPI(DiscountAPI):
#
#     def check_first_price(self, data):
#         """
#         check price value in data, update it if it empty
#         :param data: Dictionary object (mutable)
#         :return:
#         """
#         discount_first = self.get_first_discount_multiple_membership_info_dict(data['membership'],
#                                                                                discount_code=data['discount_code'],
#                                                                                currency=data['currency'])
#         print(f'discount_first={discount_first}')
#         if data['currency'] == 'usd':
#             amount_order = discount_first['usd']
#         else:
#             amount_order = discount_first['discount_price']
#         if not data['price']:
#             data['price'] = amount_order
#
#         if abs(float(amount_order) - float(data['price'])) / float(amount_order) > 0.01:
#             return False
#         if amount_order:
#             data['price'] = amount_order
#             return discount_first['order_description']
#         return False
#
#     def get_new_price(self, discount_second, data):
#         order_description, new_price = self.get_amount_second_discount(data["membership"],
#                                                                        discount_second=discount_second,
#                                                                        discount_code=data['discount_code'],
#                                                                        currency=data['currency'],
#                                                                        method=data['method'],
#                                                                        )
#
#         return new_price
#
#
# # @validate_membership_decorator
# class DiscountAPIPaypal(DiscountMultiAPI):
#     default_currency = 'usd'
#
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         if is_valid:
#             amt = new_price
#         else:
#             amt = data['price']
#
#         amt = two_decimal_number(amt)
#         crm_id = data["crm_id"]
#         if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#             # lead_fake = self.create_lead_fake(order_no, data['name'], data['phone'], data['email'], data['lead_source'],
#             #                                   data['membership'], extra_crmid= 'PAYPAL')
#         if data['web_tracking_lead_source']:
#             self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
#                                                **{key: data[key] for key in data if
#                                                   key not in ['crm_id', 'web_tracking_lead_source']})
#         session = payment_portal.PayPalTweak.combine_info(data['membership'], data['phone'], data['email'],
#                                                           data['discount_code'], data['voucher'], data['type'],
#                                                           data['name'], str(amt), data["currency"], data['lead_source'])
#         order_no = payment_portal.PayPalTweak.create_order_no(crm_id, session)
#         signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{data["membership"]}_{data["currency"]}')
#         discount_code = data['discount_code']
#         self.mark_using_unique_internal_voucher(data['voucher'])
#         if len(data['session_token']) > 0:
#             Subscription.new(crm_id=crm_id,
#                              email=data['email'],
#                              membership=data['membership'],
#                              name=data['name'],
#                              phone=data['phone'],
#                              session_token=data['session_token'],
#                              user_ip=data['user_ip'],
#                              discount_code=data['discount_code'],
#                              voucher=data['voucher'],
#                              type=data['type'],
#                              currency=data['currency'],
#                              lead_source=data['lead_source'],
#                              order_id=order_no,
#                              amount=str(amt),
#                              method='paypal'
#                              )
#
#         return {
#             'signature': signature,
#             'order_no': order_no,
#             'discount_code': discount_code
#         }
#
#
# class DiscountAPIPaypalVietnam(DiscountMultiAPI):
#     default_currency = 'usd'
#
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         amt = two_decimal_number(new_price)
#         crm_id = data["crm_id"]
#         if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         if data['web_tracking_lead_source']:
#             self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
#                                                **{key: data[key] for key in data if
#                                                   key not in ['crm_id', 'web_tracking_lead_source']})
#         self.mark_using_unique_internal_voucher(data['voucher'])
#         # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
#         return payment_portal.generate_vietnam_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
#                                                              order_description,
#                                                              data['discount_code'], data['email'], data['phone'],
#                                                              data['name'],
#                                                              data['type'], price_reducing_code=data['voucher'],
#                                                              lead_source=data['lead_source'],
#                                                              check_external_vouchers=data['check_external_vouchers'],
#                                                              combo=data.get('combo'),
#                                                              )
#
#
# class DiscountAPIStripeOnetime(DiscountMultiAPI):
#     default_currency = 'usd'
#
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         print(f'[DiscountAPIStripeOnetime] {data}')
#         if is_valid:
#             amt = new_price
#         else:
#             amt = data['price']
#
#         amt = two_decimal_number(amt)
#         crm_id = data["crm_id"]
#         if not crm_id:
#             logger.warning(f"crm_id empty: {data}")
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#             data["crm_id"] = crm_id
#             self.create_lead_fake(crm_id, data['name'], data['phone'], data['email'], data['lead_source'],
#                                   data['membership'], extra_crmid='STRIPE')
#         if data['web_tracking_lead_source']:
#             self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
#                                                **{key: data[key] for key in data if
#                                                   key not in ['crm_id', 'web_tracking_lead_source']})
#
#         user_token = ''
#         pay_with_account = data['pay_with_account']
#         extra_info = {
#             'token': data['session_token'],
#             'pay_with_account': pay_with_account
#         }
#
#         if pay_with_account == 'true':
#             msg = f"{data['session_token']} {int(time.time())}"
#             base64_bytes = base64.b64encode(msg.encode('ascii'))
#             user_token = base64_bytes.decode('ascii')
#
#         json_data = {
#             'discount_code': data['discount_code'],
#             'crm_id': crm_id,
#             'user_token': user_token
#         }
#
#         if data['order_no']:
#             payment_info = payment_portal.StripeOnetimeTweak.get_user_info(data['order_no'])
#             if payment_info:
#                 json_data['order_no'] = data['order_no']
#                 return json_data
#
#         session = payment_portal.StripeOnetimeTweak.combine_info(data['membership'],
#                                                                  data['phone'],
#                                                                  data['email'],
#                                                                  data['discount_code'],
#                                                                  data['voucher'],
#                                                                  data['type'],
#                                                                  data['name'],
#                                                                  str(amt),
#                                                                  data["currency"],
#                                                                  data['lead_source'],
#                                                                  crm_id,
#                                                                  data['device'])
#         json_data['order_no'] = payment_portal.StripeOnetimeTweak.create_order_no(crm_id, session=session, data=extra_info)
#
#         return json_data
#
#
# class DiscountAPIFundiin(DiscountMultiAPI):
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         if 'check_external_vouchers' not in data:
#             data['check_external_vouchers'] = []
#         if is_valid:
#             amt = new_price
#         else:
#             amt = data['price']
#
#         # amt = two_decimal_number(amt)
#         crm_id = data["crm_id"]
#         if not crm_id:
#             logger.warning(f"crm_id empty: {data}")
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#             data["crm_id"] = crm_id
#             lead_fake = self.create_lead_fake(crm_id, data['name'], data['phone'], data['email'], data['lead_source'],
#                                               data['membership'], extra_crmid='Fundiin')
#         if data['web_tracking_lead_source']:
#             self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
#                                                **{key: data[key] for key in data if
#                                                   key not in ['crm_id', 'web_tracking_lead_source']})
#         fields = ['order_id', 'crm_id', 'type', 'name', 'email', 'phone',
#                   'membership', 'discount_code', 'price', 'lead_source', 'check_external_vouchers']
#         obj = {key: data.get(key, ' ') for key in fields}
#         obj['second_discount_code'] = data.get('voucher', '')
#         _amount = int(amt) - sum([_['total_amount'] for _ in data['check_external_vouchers']])
#         _amount = max(int(_amount), 0)
#         obj['price'] = _amount
#         obj['amount'] = amt
#         obj['actual_amount'] = _amount
#         is_success, message = CreateOrder().call_fundiin_booking_api(obj)
#         if is_success:
#             self.mark_using_unique_internal_voucher(data['voucher'])
#             self.mark_using_external_vouchers(email=data['email'], external_vouchers=data['check_external_vouchers'])
#         return {
#             'fundiin_success': is_success,
#             'fundiin_message': message,
#         }
#
#
# class DiscountAPIMojo(DiscountMultiAPI):
#     default_currency = 'inr'
#     prefix_default = 'INFIN'
#     return_key = 'mojo_url'
#
#     @staticmethod
#     def generate_url_function(*args, **kwargs):
#         return payment_portal.generate_mojo_url(*args, **kwargs)
#
#     def generate_payment_params(self, is_valid, new_price, order_description, data):
#         if is_valid:
#             amt = new_price
#         else:
#             amt = data['price']
#
#         amt = two_decimal_number(amt)
#         crm_id = data["crm_id"]
#         if not crm_id:
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         if data['web_tracking_lead_source']:
#             self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
#                                                **{key: data[key] for key in data if
#                                                   key not in ['crm_id', 'web_tracking_lead_source']})
#
#         membership = data.get('membership', '')
#         email = data.get('email', '')  # TODO: decide to ask for email or not
#         name = data.get('name', '')
#         phone = data.get('phone', '')
#         discount_code = data.get('discount_code') or self.prefix_default
#         _type = data.get('type', 'LEAD')
#         lead_source = data.get('lead_source', '')
#         pay_url = self.generate_url_function(crm_id, membership, amt, order_description,
#                                              discount_code, email, phone, name, _type, lead_source=lead_source,
#                                              )
#         self.mark_using_unique_internal_voucher(data['voucher'])
#         return {self.return_key: pay_url}
#
#
# class DiscountAPIXendit(DiscountAPIMojo):
#     default_currency = 'Rp'  # TODO: using IDR instead of Rp
#     prefix_default = 'INFID'
#     return_key = 'pay_url'
#
#     @staticmethod
#     def generate_url_function(*args, **kwargs):
#         return payment_portal.generate_xendit_url(*args, **kwargs)
#
#
# class PaymentCOD(BaseView):
#     http_method_names = ['get']
#     get_api = 'save_cod_info'
#     get_template = 'vn/thank_pay_now_payment_GET.html'
#
#     def get(self, request):
#         try:
#             # saving unique discount code
#             cod_price_reducing_code = request.GET.get('cod_price_reducing_code', '')
#             _ = DiscountSecond(cod_price_reducing_code)
#             _.mark_unique_code_used(method='cod')
#             # end saving unique discount code
#         except:
#             logger.exception('/payment GET saving unique discount code ')
#         try:
#             payment_method = self.update_lead_cod(request)
#             web_tracking_lead_source = request.GET.get('web_tracking_lead_source')
#             lead_id = request.GET.get('record_id')
#             lead_source = request.GET.get('lead_source')
#             Affiliate.postback_new(lead_source, web_tracking_lead_source, lead_id, cookie=request.COOKIES)
#             json_data = {}
#             amt = request.GET.get('amt', 0)
#             # if not amt:
#             #     try:
#             #         lead_info = zoho.get_lead_by_lead_id(lead_id)
#             #         json_data = json.loads(lead_info)["data"][0]
#             #         amt = json_data.get('Amount', 0)
#             #     except:
#             #         pass
#             return render(request, self.get_template, {
#                 "submitted_msg": "Done",
#                 "payment_method": payment_method,
#                 "method": "COD",
#                 "amt": amt,
#                 "currency": "VND"
#             })
#         except:
#             logger.exception('/payment GET save_cod_info ')
#             return HttpResponseRedirect('/')
#
#
# @validate_membership_decorator
# class MomoUrl(BaseLeadView):
#     """
#     GET: api to get momo_url
#     """
#     http_method_names = ['get']
#     pass
#
#
# class MomoUrlDiscount(DiscountMultiAPI):
#     http_method_names = ['get']
#     payment_method = 'momo'
#     gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist
#
#     def get(self, request):
#         data = self.get_data(request.GET, request)
#         data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
#         res = self.handle(data)
#         if 'momo_url' in res:
#             return JsonResponse({'pay_url': res['momo_url']})
#         else:
#             logger.warning(f'can not gen payment param {res}')
#             raise ValueError(f'can not gen payment param {res}')
#
#
# @validate_membership_decorator
# class MojoUrl(BaseLeadView):
#     http_method_names = ['get']
#     get_api = 'gen mojo payment url'
#     prefix_default = 'INFIN'
#
#     def get(self, request):
#         membership = request.GET.get('membership', '')
#         email = request.GET.get('email', '')
#         record_id = request.GET.get('record_id', '')
#         name = request.GET.get('name', '')
#         phone = request.GET.get('phone', '')
#         discount_code = request.GET.get('discount_code', self.prefix_default)
#         currency = request.POST.get('currency', '')
#         _type = request.GET.get('type', 'LEAD')
#         lead_source = request.GET.get('lead_source', '')
#         if not record_id:
#             record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         order_description, amount = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
#         pay_url = payment_portal.generate_mojo_url(record_id, membership, amount, order_description,
#                                                    discount_code, email, phone, name, _type, lead_source=lead_source,
#                                                    )
#         return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')
#
#
# @validate_membership_decorator
# class XenditUrl(BaseLeadView):
#     http_method_names = ['get']
#     get_api = 'gen xendit payment url'
#     prefix_default = 'INFID'
#     default_currency = 'Rp'
#
#     def get(self, request):
#         membership = request.GET.get('membership', '')
#         email = request.GET.get('email', '')
#         record_id = request.GET.get('record_id', '')
#         name = request.GET.get('name', '')
#         phone = request.GET.get('phone', '')
#         discount_code = request.GET.get('discount_code', self.prefix_default)
#         currency = request.POST.get('currency', '')
#         _type = request.GET.get('type', 'LEAD')
#         lead_source = request.GET.get('lead_source', '')
#         if not record_id:
#             record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         order_description, amount = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
#         pay_url = payment_portal.generate_xendit_url(record_id, membership, amount, order_description,
#                                                      discount_code, email, phone, name, _type, lead_source=lead_source,
#                                                      )
#         return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')
#
#
# @validate_membership_decorator
# class PayooForm(BaseLeadView):
#     http_method_names = ['get']
#     get_api = 'gen payoo params form'
#
#     def get(self, request):
#         membership = request.GET.get('membership', '')
#         email = request.GET.get('email', '')
#         record_id = request.GET.get('record_id', '')
#         name = request.GET.get('name', '')
#         phone = request.GET.get('phone', '')
#         discount_code = request.GET.get('discount_code', '')
#         currency = request.POST.get('currency', '')
#         _type = request.GET.get('type', 'LEAD')
#         lead_source = request.GET.get('lead_source', '')
#         if not record_id:
#             record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
#         parsed_url = urlparse(request.META.get('HTTP_REFERER', 'Direct'))
#         return HttpResponse(json.dumps(payment_portal.generate_payoo_params(amount_order,
#                                                                             order_description, membership, name, phone,
#                                                                             email, record_id, discount_code, data_type=_type,
#                                                                             lead_source=lead_source,
#                                                                             domain=f'{parsed_url.scheme}://{parsed_url.netloc}')
#                                        ), content_type='application/json')
#
#
# class PayooFormDiscount(DiscountMultiAPI):
#     http_method_names = ['get']
#     get_api = 'gen payoo params form'
#     payment_method = 'payoo'
#     gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist
#
#     def get(self, request):
#         data = self.get_data(request.GET, request)
#         data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
#         res = self.handle(data)
#         return JsonResponse(res)
#
#
# @validate_membership_decorator
# class StripeSubOrder(BaseLeadView):
#     http_method_names = ['get']
#
#     def get(self, request):
#         membership = request.GET.get('membership', '')
#         email = request.GET.get('email', '')
#         record_id = request.GET.get('record_id', '')
#         name = request.GET.get('name', '')
#         phone = request.GET.get('phone', '')
#         discount_code = request.GET.get('discount_code', '')
#         currency = request.POST.get('currency', '')
#         _type = request.GET.get('type', 'LEAD')
#         lead_source = request.GET.get('lead_source', '')
#         session_token = request.GET.get('session_token', '')
#         pay_with_account = request.GET.get('pay_with_account', '')
#
#         if not record_id:
#             record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
#
#         user_token = ''
#         extra_info = {
#             'token': session_token,
#             'pay_with_account': pay_with_account,
#         }
#
#         if pay_with_account == 'true':
#             msg = f"{session_token} {int(time.time())}"
#             base64_bytes = base64.b64encode(msg.encode('ascii'))
#             user_token = base64_bytes.decode('ascii')
#
#         obj = {
#             'order_id': payment_portal.generate_stripe_sub_order(amount_order,
#                                                                  order_description,
#                                                                  membership,
#                                                                  name,
#                                                                  phone,
#                                                                  email,
#                                                                  record_id,
#                                                                  discount_code,
#                                                                  data_type=_type,
#                                                                  lead_source=lead_source,
#                                                                  extra_info=extra_info),
#             'user_token': user_token,
#         }
#         return HttpResponse(json.dumps(obj), content_type='application/json')
#
#
# class ShopeeQRCode(DiscountMultiAPI):
#     http_method_names = ['get']
#     get_api = 'gen shopee params qr'
#     payment_method = 'shopee-qr'
#     gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist
#
#     def get(self, request):
#         data = self.get_data(request.GET, request)
#         data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
#         res = self.handle(data)
#         if self.payment_method in res:
#             obj = res[self.payment_method]
#         else:
#             logger.warning(f'can not gen payment param {res}')
#             raise ValueError(f'can not gen payment param {res}')
#         if 'actual_amount' in res:
#             obj['amount'] = res['actual_amount']
#         return JsonResponse(obj)
#
#
# class ShopeeCode(ShopeeQRCode):
#     http_method_names = ['get']
#     get_api = 'gen shopee params'
#     payment_method = 'shopee-mobile'
#     gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist
#
#
# class PayooQRCode(DiscountMultiAPI):
#     http_method_names = ['get']
#     get_api = 'gen payoo params qr'
#     payment_method = 'qr-code'
#     payment_key = 'payoo_qr'
#     gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist
#
#     def get(self, request):
#         data = self.get_data(request.GET, request)
#         data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
#         res = self.handle(data)
#         if self.payment_key not in res:
#             logger.warning(f'can not gen payment param {self.payment_method} {res}')
#             raise ValueError(f'can not gen payment param {res}')
#         return JsonResponse(res[self.payment_key])
#
#
# class DiscountPayooQRCode(PayooQRCode):
#     pass
#
#
# class PaymentDeal(BaseLeadView):
#     http_method_names = ['get']
#     get_template = 'vn/pay_now_payment.html'
#     # paypal_ID = '2PJCQ3AV6RLFA'
#     allow_paypal = True
#     allow_discount = True
#
#     def get(self, request, deal_id):
#         discount_code = request.GET.get('prefix', 'TELVI').upper()
#         redirect_url = self.redirect_url(request)
#         if not deal_id:
#             return HttpResponseRedirect(redirect_url)
#
#         logger.info(f"User payment by Deal with deal_id: {deal_id}")
#         currency = 'vnd'
#         deal_info = zoho.get_deal_from_deal_zoho(deal_id)
#
#         if deal_info:
#             lead_source = deal_info['Lead_Source'] or ''
#             logger.info(f'User payment by Deal, deal info: {deal_info}')
#             name, email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
#             if stage.lower() == 'closed won' or deal_info.get('Code'):
#                 return HttpResponseRedirect(redirect_url)
#             if not email:
#                 return HttpResponseRedirect(redirect_url)
#             discount_code = deal_info.get('Discount_Code_Selling_Price') or discount_code
#             return self.render(request, name, email, phone, membership, lead_source, discount_code, currency, crm_id,
#                                crm_type='DEAL')
#         else:
#             logger.warning(f"Can't get deal by deal_id: {deal_id}")
#             return HttpResponseRedirect(redirect_url)
#
#
# class PaymentLead(BaseLeadView):
#     http_method_names = ['get']
#     get_template = 'vn/pay_now_payment.html'
#     # paypal_ID = '2PJCQ3AV6RLFA'
#     allow_paypal = True
#     allow_discount = True
#
#     def get(self, request, lead_id):
#         discount_code = request.GET.get('prefix', 'TELVI').upper()
#         redirect_url = self.redirect_url(request)
#
#         if not lead_id:
#             return HttpResponseRedirect(redirect_url)
#
#         lead_info = zoho.get_lead_by_lead_id(lead_id)
#         logger.info("User payment by Lead with lead_id %s" % lead_id)
#         if lead_info:
#             logger.info("User payment by Lead, lead info: %s" % lead_info)
#             currency = 'vnd'
#             try:
#                 json_data = json.loads(lead_info)["data"][0]
#                 email = json_data.get('Email')
#                 if not email:
#                     return HttpResponseRedirect(redirect_url)
#                 membership = zoho.get_membership(json_data)
#                 name = json_data['Full_Name']
#                 phone = json_data['Phone']
#                 lead_source = json_data['Lead_Source'] or ''
#                 discount_code = json_data.get('Discount_Code_Selling_Price') or discount_code
#             except Exception:
#                 logger.exception('PaymentLead')
#                 return HttpResponseRedirect(redirect_url)
#             return self.render(request, name, email, phone, membership, lead_source, discount_code, currency, lead_id,
#                                crm_type='LEAD')
#         else:
#             logger.warning("can't get lead by id %s" % lead_id)
#             return HttpResponseRedirect(redirect_url)
#
#
# class PaymentLeadSpecial(PaymentLead):
#     http_method_names = ['get']
#     get_template = 'vn/pay_now_payment.html'
#     discount_code = 'TLSALE'
#     allow_paypal = True
#     allow_discount = True
#
#     # def get_amount(self, membership, discount_code='', currency=''):
#     #     order_description, amount_order =
#
#     # def get_first_discount_plan(self, membership, discount_code='', currency=''):
#     #     _ = super(PaymentLeadSpecial, self).get_first_discount_plan(membership, discount_code='', currency='')
#     #     _.update(
#     #         {
#     #             'discount_percent': discount_percent,
#     #             'discount_price': discount_price,
#     #             'usd': usd,
#     #         }
#     #     )
#     #     return _
#
#
# class AjaxVat(BaseLeadView):
#     def post(self, request):
#         print("CALL AJAX VAT")
#         data = request.POST.dict()
#         try:
#             OrderVAT.update_or_create(**data)
#             return HttpResponse(json.dumps({}), content_type='application/json')
#         except:
#             logger.exception('Add new order vat fail')
#             return HttpResponse(json.dumps({}), content_type='application/json')
#
#
# # TODO: if inheriting BaseLeadView: '1 x lifetime_membership' -> '1 x Khóa học nói tiếng Anh ELSA không giới hạn'
# # -> mapping to Tomia name: if .startwiths('1') ...
# class AjaxPayment(BaseLeadView):
#     def post(self, request):
#         email = request.POST.get('email', '')
#         membership = request.POST.get('membership')
#         membership_dict_raw = request.POST.get('membership_dict')
#         membership_dict = None
#         if not membership and membership_dict_raw:
#             try:
#                 membership_dict = json.loads(membership_dict_raw)
#                 membership = MultiMembership.join_memberships(membership_dict)
#             except:
#                 logger.warning(f'incorrect membership_dict_raw format {membership_dict_raw} from {request.path}')
#         membership = membership or 'lifetime_membership'
#         if not self.validate_membership(membership, membership_dict=membership_dict):
#             return HttpResponse(json.dumps({'record_id': '', 'error': 'incorrect membership'}), content_type='application/json')
#         name = request.POST.get('name', '')
#         phone = request.POST.get('phone', '')
#         lead_source = request.POST.get('lead_source', '')
#         web_tracking_lead_source = request.POST.get('web_tracking_lead_source', lead_source)
#         facebook_adset = request.POST.get('facebook_adset', '')
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#
#         gclid_field = request.POST.get('gclid_field', '')
#
#         utm_source = request.POST.get('source', '')
#         utm_campaign = request.POST.get('campaign', '')
#         utm_content = request.POST.get('content', '')
#         utm_term = request.POST.get('term', '')
#
#         currency = request.POST.get('currency', 'vnd')
#         order_description, amount_order = self.get_first_discount_amount_and_description(membership,
#                                                                                          discount_code=discount_code,
#                                                                                          currency=currency)
#         # TODO: refactor with momo/payoo discount
#         new_param = {
#             'campaign_id': request.POST.get('campaign_id'),
#             'adset_id': request.POST.get('adset_id'),
#             'ads_id': request.POST.get('ad_id'),
#             'Amount': amount_order,
#             'Package_Name': order_description.upper(),
#         }
#         order_info = {
#             'Lead_source': lead_source,
#             'Discount_Code': discount_code,
#             'Amount': amount_order,
#             'Package': membership,
#             'quantity_package': membership,
#             'amount_dict': self.get_amount_dict(membership, discount_code=discount_code, currency=currency),
#             'Package_Name': order_description.upper(),
#             'Currency': currency.upper(),
#         }
#         email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
#                                                             email) else email
#         validate_info = self.validate_form(phone, name)
#         if not validate_info['status']:
#             return JsonResponse({
#                 'validate_status': validate_info['status'],
#                 'message': validate_info['message']
#             })
#         logger.info(
#             "{} purchased {} from {} through facebook_adset {} with discount_code {}. Campaign: {}".format(email,
#                                                                                                            membership,
#                                                                                                            utm_source,
#                                                                                                            facebook_adset,
#                                                                                                            discount_code,
#                                                                                                            utm_campaign))
#
#         lead = self.check_phone_submit(phone, lead_source)
#         if lead:
#             self.update_lead_package(lead, membership, order_info=order_info)
#             return HttpResponse(json.dumps({'record_id': lead.CRMID}), content_type='application/json')
#             # save lead to database
#         lead = self.create_lead_database(name, phone, email, lead_source, membership,
#                                          facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
#                                          gclid_field, **new_param)
#         try:
#             search = request.POST.get('search', self.get_referrer(request))
#             query_dict = self.search_to_json(search)
#             post_data = request.POST.dict()
#
#             cookie = request.COOKIES
#             cookie["user_agent"] = request.META.get("HTTP_USER_AGENT", "")
#             cookie["user_ip"] = request.META.get("REMOTE_ADDR", "")
#
#             crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
#                                           post_data=post_data, query_dict=query_dict, order_info=order_info,
#                                           cookie=cookie)
#             if web_tracking_lead_source:
#                 self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                    query_dict=self.get_query_dict(request),
#                                                    cookie=request.COOKIES)
#
#             lead.CRMID = crm_id
#             try:
#                 lead.save()
#             except:
#                 pass
#             return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')
#         except:
#             logger.exception('Add new lead to crm fail')
#             return HttpResponse(json.dumps({'record_id': ''}), content_type='application/json')
#
#
# class AjaxCheckLead(View):
#     def get(self, request):
#         phone = request.GET.get('phone', '')
#         lead = Leads.objects.filter(phone=phone).count() > 0
#         issetsLead = False
#         if lead:
#             issetsLead = True
#         return HttpResponse(json.dumps({'status': issetsLead}), content_type='application/json')
#
#
# class CheckPayment(BaseView):
#     """
#     API to check if a phone is already submitted and validate form
#     """
#
#     def get(self, request):
#         phone = request.GET.get('phone', '')
#         name = request.GET.get('name', '')
#         can_payment = True
#         # if self.check_phone_submit(phone):
#         #     can_payment = False
#         validate_info = self.validate_form(phone, name)
#
#         return JsonResponse({
#             'can_payment': can_payment,
#             'validate_status': validate_info['status'],
#             'message': validate_info['message']
#         })
#
#
# class ValidatePayment(BaseView):
#     """
#     API to validation data payment
#     """
#
#     def get(self, request):
#         phone = request.GET.get('phone', '')
#         name = request.GET.get('name', '')
#
#         validate_info = self.validate_form(phone, name)
#
#         return JsonResponse({
#             'validate_status': validate_info['status'],
#             'message': validate_info['message']
#         })
#
#
# class AjaxGlobalLead(BaseLead, LandingPageDiscount):
#     # TODO: /aff stops working -> refactor?
#     def create_lead_global(self, crm_id, currency, country, lead_source, discount_code, membership,
#                            search, email, name, phone, gclid_field):
#         data = self.search_to_json(search)
#         leadGlobal = LeadsGlobal(
#             email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
#             country=country, discount_code=discount_code, search=search[:300],
#             gclid_field=gclid_field, data=data, crm_id=crm_id
#         )
#         try:
#             logger.info(f"Sync lead to database {leadGlobal.email}")
#             leadGlobal.save()
#         except Exception as e:
#             logger.error(f"Fail sync lead to database {str(e)}")
#
#         return leadGlobal
#
#     def post(self, request):
#         email = request.POST.get('email', '')
#         membership = request.POST.get('membership', '')
#         name = request.POST.get('name', '')
#         phone = request.POST.get('phone', '')
#         lead_source = request.POST.get('lead_source', '')
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#         gclid_field = request.POST.get('gclid_field', '')
#         search = request.POST.get('search', self.get_referrer(request))
#         currency = request.POST.get('currency', 'usd')
#         country = get_ip(request)
#         crm_id = request.POST.get('crm_id')
#         web_tracking_lead_source = request.POST.get('web_tracking_lead_source', lead_source)
#         if not crm_id:
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         if web_tracking_lead_source:
#             self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                query_dict=self.get_query_dict(request),
#                                                cookie=request.COOKIES)
#         lead = self.create_lead_global(crm_id, currency, country, lead_source, discount_code, membership, search, email,
#                                        name, phone, gclid_field)
#         return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')
#
#
# class AjaxIdLead(BaseLead):
#     def create_lead_id(self, crm_id, currency, country, lead_source, discount_code, membership,
#                        search, email, name, phone, gclid_field):
#         try:
#             now = datetime.datetime.now()
#             formatted_date = now.strftime("%Y-%m-%d")
#             gsheet.post_to_id_lead(crm_id, name, email, phone, membership, discount_code, lead_source, search,
#                                    formatted_date)
#         except Exception as e:
#             logger.error(f"Fail sync lead to database {str(e)}")
#
#     def post(self, request):
#         email = request.POST.get('email', '')
#         membership = request.POST.get('membership', '')
#         name = request.POST.get('name', '')
#         phone = request.POST.get('phone', '')
#         lead_source = request.POST.get('lead_source', '')
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#         gclid_field = request.POST.get('gclid_field', '')
#         search = request.POST.get('search', self.get_referrer(request))
#         currency = request.POST.get('currency', 'usd')
#         country = get_ip(request)
#         crm_id = request.POST.get('crm_id')
#         web_tracking_lead_source = request.POST.get('web_tracking_lead_source', lead_source)
#         if not crm_id:
#             crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         if web_tracking_lead_source:
#             self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                query_dict=self.get_query_dict(request),
#                                                cookie=request.COOKIES)
#         self.create_lead_id(crm_id, currency, country, lead_source, discount_code, membership, search, email,
#                             name, phone, gclid_field)
#         return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')
#
#
# class ChatBotView(BaseLeadView):
#     http_method_names = ['post']
#
#     def get_query_dict(self, request):
#         search = request.POST.get('search', self.get_referrer(request))
#         return self.search_to_json(search)
#
#     def post(self, request):
#         try:
#             token_hook = request.headers.get('Token-Hook')
#             if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
#                 logger.warning('/api/integration-chatbotl :: Token hook is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "invalid hash"}), content_type='application/json', status=401)
#             data = request.POST.dict()
#             # logger.info(f"[INVESTIGATE]_1{__class__.__name__}:::: {data}")
#             if not data:
#                 try:
#                     data = json.loads(request.body.decode('utf-8'))
#                     # logger.info(f"[INVESTIGATE]_2{__class__.__name__}:::: {data}")
#                 except:
#                     logger.warning('/api/integration-chatbot :: No data found')
#                     return HttpResponse(json.dumps(
#                         {'msg': "missing data"}), content_type='application/json', status=400)
#             try:
#                 """data require to have key 'messenger_user_id"""
#                 # logger.info(f"[INVESTIGATE]_3{__class__.__name__}:::: {data}")
#                 if not data['messenger_user_id']:
#                     raise KeyError('messenger_user_id')
#                 messenger_user_id = data['messenger_user_id']
#
#                 _phone = data.get('phone_number', '')
#                 phone_number = check_phone(_phone)
#                 email = data.get('email', '')
#                 email = email_validator(email)
#                 if not phone_number:
#                     return HttpResponse(json.dumps(
#                         {'msg': "Wrong phone number"}), content_type='application/json', status=400)
#
#                 name = str(data.get('last_name', '')) + ' ' + str(data.get('first_name', ''))
#                 package = data.get('package', 'lifetime_membership')
#                 amount = data.get('amount', 1995000)
#                 ad_id = data.get('ref', '')
#                 source = data.get('source', '')
#                 promotion = data.get('promotion', '')
#                 plugin = data.get('plugin', '')
#                 level = data.get('level', '')
#                 street = data.get('street', '')
#                 ward = data.get('ward', '')
#                 district = data.get('district', '')
#                 city = data.get('city', '')
#                 note = data.get('note', '')
#
#                 # Save new lead to CRM
#                 crm_id = self.create_chatbot_lead(last_name=name, phone_number=phone_number, email=email,
#                                                   package=package,
#                                                   amount=amount, ad_id=ad_id, source=source, promotion=promotion,
#                                                   plugin=plugin, level=level, messenger_user_id=messenger_user_id,
#                                                   street=street, ward=ward, district=district, city=city, note=note,
#                                                   chat_type='Chatfuel'
#                                                   )
#                 # logger.info(f"[INVESTIGATE]_4{__class__.__name__}:::: {crm_id}")
#                 data['name'] = name
#                 data['phone'] = phone_number
#                 data['lead_id'] = crm_id
#                 data['email'] = email
#                 # logger.info(f"[INVESTIGATE]_5{__class__.__name__}:::: {data}")
#                 # all data remain in data is saved to json column data
#                 ChatbotLead.update_or_create_with_lead(**data)
#             except KeyError as e:
#                 msg = f'Wrong/Missing key!!!!!!!! {e}'
#                 logger.error(f"[INVESTIGATE]::: {msg} and data:: {data}")
#                 return HttpResponse(json.dumps(
#                     {'msg': msg}), content_type='application/json', status=400)
#             except Exception as e:
#                 logger.exception('/api/integration-chatbot')
#                 return HttpResponse(json.dumps(
#                     {
#                         'msg': 'Can not save to database {}'.format(e),
#                     }), content_type='application/json', status=500)
#
#             return HttpResponse(
#                 content=json.dumps(
#                     {'msg': 'Success',
#                      **data,
#                      }
#                 ),
#                 content_type='application/json',
#                 status=200)
#         except Exception as e:
#             logger.exception('/api/integration-chatbot :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=400)
#
#
# class ChatbotPayment(DiscountAPI):
#     http_method_names = ['get']
#     gen_payment_params = True
#     method = 'momo'
#
#     def get_query_dict(self, request):
#         search = self.get_referrer(request)
#         return self.search_to_json(search)
#
#     def get(self, request):
#         messenger_user_id = request.GET.get('messenger_user_id')
#         email = request.GET.get('email', '')
#         email = email_validator(email)
#         data = {
#             'messenger_user_id': messenger_user_id,  # Thís one is key id
#             'voucher': request.GET.get('voucher', ''),
#             'discount_code': request.GET.get('discount_code', 'TELVI'),
#             'lead_source': 'CB_Direct',  # Default is `CB_Direct`
#             'membership': request.GET.get('membership') or 'lifetime_membership',
#             'price': int(request.GET.get('price', 1995000)),
#             'name': str(request.GET.get('last_name', '')) + ' ' + str(request.GET.get('first_name', '')),
#             'email': email,
#             'phone': request.GET.get('phone_number'),
#             'currency': request.GET.get('currency', 'vnd').lower(),
#             'crm_id': request.GET.get('crm_id', ''),
#             'lead_id': request.GET.get('crm_id', ''),  # for ChatbotLead
#             'street': request.GET.get('street', ''),
#             'ward': request.GET.get('ward', ''),
#             'district': request.GET.get('district', ''),
#             'city': request.GET.get('city', ''),
#             'type': request.GET.get('type', 'LEAD'),
#             'method': request.GET.get('method', self.method),
#             'web_tracking_lead_source': request.GET.get('web_tracking_lead_source', 'CB_Direct'),
#             'note': request.GET.get('note', '')
#         }
#
#         if not data.get('lead_id'):
#             lead, created = ChatbotLead.get_or_create(**data)
#         else:
#             lead, created = ChatbotLead.get_or_create_with_lead(**data)
#         if not created:
#             data['name'] = data.get('name') or lead.name
#             data['email'] = data.get('email') or lead.email
#             data['phone'] = data.get('phone') or lead.phone
#             data['crm_id'] = data.get('crm_id') or lead.lead_id
#         else:
#             _phone = data['phone']
#             phone_number = check_phone(_phone)
#             if not phone_number:
#                 return HttpResponse(json.dumps(
#                     {'msg': "Wrong phone number"}), content_type='application/json', status=400)
#
#             lead_id = self.create_chatbot_lead(last_name=data['name'], phone_number=phone_number, email=data['email'],
#                                                package=data['membership'], amount=data['price'],
#                                                ad_id='', source='', promotion='', plugin='', level='',
#                                                messenger_user_id=messenger_user_id, street=data['street'],
#                                                ward=data['ward'], district=data['district'], city=data['city'],
#                                                note=data['note'], chat_type='Chatfuel'
#                                                )
#
#             data['crm_id'] = lead_id
#             # logger.info(f"[INVESTIGATE]_3{__class__.__name__}:::: {data}")
#             lead.lead_id = lead_id
#             lead.save()
#
#         json_response = self.handle(data)
#         momo_url = json_response.get('momo_url')
#         if momo_url:
#             return redirect(momo_url)
#         else:
#             if json_response.get('payoo_checksum') and json_response.get('order_for_payoo'):
#                 body = {
#                     'data': json_response.get('order_for_payoo'),
#                     'checksum': json_response.get('payoo_checksum'),
#                     'refer': settings.DOMAIN,
#                     'restrict': 0,
#                     'pm': '',
#                     'bc': '',
#                 }
#                 payoo_endpoint = settings.PAYOO_API
#                 response = requests.post(payoo_endpoint, json=body)
#                 logger.info(f'payoo api {response.text}')
#                 if response.json()['result'] == 'success':
#                     payoo_url = response.json()['order']['payment_url']
#                     return redirect(payoo_url)
#             if self.method == 'cod':
#                 try:
#                     request.GET._mutable = True
#                     request.GET.update({'record_id': data['crm_id']})
#                     request.GET._mutable = False
#                     return PaymentCOD().get(request)
#                 except:
#                     logger.exception('Chatbot COD')
#             return JsonResponse(json_response)
#
#
# class ChatbotPaymentPayoo(ChatbotPayment):
#     method = 'payoo'
#
#
# class ChatbotPaymentCOD(ChatbotPayment):
#     method = 'cod'
#
#
# class ChatbotManyChat(BaseLeadView):
#     http_method_names = ['post']
#
#     def get_query_dict(self, request):
#         search = request.POST.get('search', self.get_referrer(request))
#         return self.search_to_json(search)
#
#     def post(self, request):
#         try:
#             token_hook = request.headers.get('Token-Hook')
#             if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
#                 logger.warning('/api/manychat :: Token hook is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "invalid hash"}), content_type='application/json', status=401)
#             data = request.POST.dict()
#             if not data:
#                 try:
#                     data = json.loads(request.body.decode('utf-8'))
#                 except:
#                     logger.warning('/api/manychat :: No data found')
#                     return HttpResponse(json.dumps(
#                         {'msg': "missing data"}), content_type='application/json', status=400)
#
#             try:
#                 """data require to have key 'messenger_user_id"""
#
#                 if not data['messenger_user_id']:
#                     raise KeyError('messenger_user_id')
#                 messenger_user_id = data['messenger_user_id']
#
#                 _phone = data.get('phone_number', '')
#                 phone_number = check_phone(_phone)
#                 email = data.get('email', '')
#                 email = email_validator(email)
#                 if not phone_number:
#                     return HttpResponse(json.dumps(
#                         {'msg': "Wrong phone number"}), content_type='application/json', status=400)
#
#                 name = str(data.get('last_name', '')) + ' ' + str(data.get('first_name', ''))
#                 package = data.get('package', 'lifetime_membership')
#                 amount = data.get('amount', 1995000)
#
#                 crm_id = self.create_chatbot_lead(last_name=name, phone_number=phone_number, email=email,
#                                                   package=package, amount=amount, ad_id='', source='', promotion='',
#                                                   plugin='', level='', messenger_user_id=messenger_user_id,
#                                                   street='', ward='', district='', city='', note='',
#                                                   chat_type='ManyChat'
#                                                   )
#
#                 data['name'] = name
#                 data['phone'] = phone_number
#                 data['lead_id'] = crm_id
#                 data['email'] = email
#
#                 # all data remain in data is saved to json column data
#                 ChatbotLead.update_or_create_with_lead(**data)
#             except KeyError as e:
#                 msg = f'Wrong/Missing key!!!!!!!! {e}'
#                 logger.error(f"[INVESTIGATE]::: {msg} and data:: {data}")
#                 return HttpResponse(json.dumps(
#                     {'msg': msg}), content_type='application/json', status=400)
#             except Exception as e:
#                 logger.exception('/api/integration-chatbot')
#                 return HttpResponse(json.dumps(
#                     {
#                         'msg': 'Can not save to database {}'.format(e),
#                     }), content_type='application/json', status=500)
#
#             return HttpResponse(
#                 content=json.dumps(
#                     {'msg': 'Success',
#                      **data,
#                      }
#                 ),
#                 content_type='application/json',
#                 status=200)
#
#
#
#         except Exception as e:
#             logger.exception('/api/manychat :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=400)
