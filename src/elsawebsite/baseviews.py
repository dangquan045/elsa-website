# import datetime
# import json
# import logging
# import re
# import time
# import uuid
# from urllib import parse
#
# from django.conf import settings
# from django.contrib.admin.utils import flatten
# from django.contrib.gis.geoip2 import GeoIP2
# from django.http import HttpResponseRedirect, HttpResponse
# from django.shortcuts import render
# from django.template import Template, RequestContext
# from django.template.loader import get_template
# from django.utils import timezone
# from django.utils.http import is_safe_url
# from django.views import View
#
# from api.models import SuccessPayment, ReferralPayment, Referral, TrackingLeadSource, OrderVAT, Subscription
# from api.models_campaign import CampaignK12Registration, CampaignK12EntryIDs
# from configuration.data import configuration
# from discount.models import DiscountCode, GotitDiscountCode, SodexotDiscountCode
# from elsawebsite.discount_plan import DiscountFirst, DiscountSecond, BUY1GET1, PACKAGES, ORDER_DESCRIPTION
# from elsawebsite.utils import email, fpt
# from elsawebsite.utils import s3
# from elsawebsite.utils.dsm_client import send_data_to_dsm_server
# from elsawebsite.utils.province import get_vn_provinces
# from elsawebsite.utils.redis import mem_cache as EXCHANGE_CRM_MEM
# from helper import profile as pf
# from zohoelsa.models import Leads, LeadsFake
# from .account_views import handle_redeem
# from .exception import *
# from .utils import gsheet, zoho, payment_portal, discount, interval, voucher_util
# from .utils.affiliate_tracking import Affiliate
# from .utils.gotit_api import gotit_mark_used_voucher
# from .utils.sodexo_api import sodexo_mark_used_vouchers
# from .utils.voucher_util import OXFORD_BOOKS
# from .utils.website import get_time
#
# PAYPAL_METHOD = settings.PAYPAL_METHOD
# INSTAMOJO_METHOD = settings.INSTAMOJO_METHOD
# reader = GeoIP2(settings.GEOIP_PATH)
#
# logger = logging.getLogger(__name__)
# log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
#                                                                         pre_message='Visiting cookie log on pre-payment view',
#                                                                         pos_message='Useful for tracking user')
#
#
# class BaseView(View):
#
#     @staticmethod
#     def free_voucher(membership_param='three_months_credit', prefix='COVID', is_new=False):
#         """
#         2 days expire free voucher
#         :param membership_param:
#         :param prefix:
#         :param is_new: only_new_users
#         :return:
#         """
#         discount_code = prefix
#         quantity = 1
#         discount_percent = 100
#         amt = 0
#
#         d = timezone.now() + datetime.timedelta(days=2)
#         expire_at = d.strftime('%Y%m%d')
#         voucher_dict = voucher_util.gen_voucher_list(membership_param, quantity, discount_percent, discount_code, amt,
#                                                      expire_at=expire_at, is_new=is_new, prevent_multiple_free=True)
#         return BasePaymentView.list_from_dict(voucher_dict, False)
#
#     @pf.run_async_in_thread
#     def save_web_tracking_lead_source(self, crm_id, web_tracking_lead_source, **kwargs):
#         TrackingLeadSource.get_or_create(crm_id=crm_id, web_tracking_lead_source=web_tracking_lead_source, **kwargs)
#
#     @staticmethod
#     def get_web_tracking_lead_source(crm_id):
#         return TrackingLeadSource.get_tracking_lead_source(crm_id)
#
#     @staticmethod
#     def get_web_tracking_data(crm_id):
#         return TrackingLeadSource.get_tracking_data(crm_id)
#
#     @staticmethod
#     def display_discount(prefix='', currency='', lead_source=''):
#         # discount_codes = {'payoo': 'PAYOO50', 'OL': 'OP30'}
#         # codes = {method: DiscountCode.get(discount_codes[method]) for method in discount_codes}
#         # data = {method: {
#         #     'can_apply': codes[method].is_valid_silent(prefix, currency, lead_source, method=method)
#         #                  and codes[method].is_available(),
#         #     'code': discount_codes[method],
#         #     'value': codes[method].max_value(),
#         # } for method in codes if codes[method]}
#         data = {
#             'OL': {
#                 'can_apply': True,
#                 'code': '',
#                 'value': '',
#             }
#         }
#         return data
#
#     @staticmethod
#     def code_applied(price_reducing_code):
#         if price_reducing_code:
#             DiscountCode.count_apply(price_reducing_code)
#
#     @staticmethod
#     def redirect_url(request):
#         redirect_url = request.META.get('HTTP_REFERER', '/')
#         if not is_safe_url(redirect_url, allowed_hosts={'elsaspeak.com'}, require_https=True):
#             logger.warning(f'redirect url {redirect_url} is not safe')
#             redirect_url = '/'
#         return redirect_url
#
#     # def get_amount_discount_by_payment_method(self, membership, *args, **kwargs):
#     #     order_description, amount_order = self.get_first_discount_amount_and_description(membership, *args, **kwargs)
#     #     discount_payoo_momo = 0
#     #     # if membership in ('one_year_credit', 'lifetime_membership'):
#     #     #     discount_payoo_momo = -30000
#     #     return order_description, int(amount_order) + discount_payoo_momo
#
#     @staticmethod
#     def get_first_discount_single_membership_info_dict(membership, discount_code='', currency=''):
#         discount_first = DiscountFirst(discount_code, currency)
#         return discount_first.get(membership)
#
#     def get_first_discount_amount_and_description(self, membership, discount_code='', currency=''):
#         _ = self.get_first_discount_single_membership_info_dict(membership, discount_code=discount_code, currency=currency)
#         if currency == 'usd':
#             return _['order_description'], _['usd']
#         return _['order_description'], _['discount_price']
#
#     def get_final_amount_and_description(self, membership, *args, **kwargs):
#         return self.get_first_discount_amount_and_description(membership, *args, **kwargs)
#
#     @staticmethod
#     def is_mobile(request):
#         mobile_agent_re = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)
#         if mobile_agent_re.match(request.META['HTTP_USER_AGENT']):
#             return True
#         else:
#             return False
#
#     @staticmethod
#     def update_lead_address_database(record_id, address):
#         try:
#             # lead = Leads.objects.get(CRMID=record_id)
#             # lead.address = address
#             # lead.save()
#             Leads.objects.filter(CRMID=record_id).update(address=address)
#         except Exception as e:
#             logger.exception(f"Failed saving lead (id {record_id})")
#
#     @staticmethod
#     def update_lead_address_crm(*args, **kwargs):
#         return zoho.update_lead_address(*args, **kwargs)
#
#     @staticmethod
#     def create_lead_crm(*args, **kwargs):
#         return zoho.create_lead_crm(*args, **kwargs)
#
#     @staticmethod
#     def create_chatbot_lead(*args, **kwargs):
#         return zoho.create_chatbot_lead(*args, **kwargs)
#
#     @staticmethod
#     def create_lead_database(name, phone, email, lead_source, membership,
#                              facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
#                              gclid_field='', **kwargs):
#         lead = Leads(
#             email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
#             utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
#             utm_content=utm_content, utm_term=utm_term, extra_col=json.dumps(kwargs), CRMID=kwargs.get('CRMID', '')
#         )
#         try:
#             logger.info(f"Sync lead to database {lead.id}")
#             lead.save()
#         except:
#             logger.error(f"Fail sync lead to database {lead.id}")
#
#         return lead
#
#     @staticmethod
#     def create_lead_fake(crm_id_fake, name, phone, email, lead_source, membership,
#                          facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
#                          gclid_field='', extra_crmid='', **kwargs):
#         lead = LeadsFake(
#             crmid_fake=crm_id_fake, email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
#             utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
#             utm_content=utm_content, utm_term=utm_term, extra_crmid=extra_crmid, extra_col=json.dumps(kwargs)
#         )
#         try:
#             logger.info(f"Sync lead fake to database {lead.id}")
#             lead.save()
#         except Exception as e:
#             logger.error(f"Fail sync lead fake to database {str(e)}")
#
#         return lead
#
#     @staticmethod
#     def check_phone_submit(phone, lead_source=''):
#         """
#         Check if this phone has submit today
#         """
#         check = Leads.objects.filter(phone=phone).last()
#         logger.info("Leads.objects.filter(phone=phone).last(): %s" % check)
#         if check and lead_source != 'AT':
#             now = timezone.now()
#             try:
#                 time_check = now - check.created
#             except:
#                 time_check = now.replace(tzinfo=None) - check.created
#             if time_check.total_seconds() / 60 < 840:
#                 return check
#         return False
#
#     def update_lead_cod(self, request):
#         record_id = request.GET.get('record_id')
#         street = request.GET.get('Street')
#         date = request.GET.get('date')
#         city = request.GET.get('city', '')
#         district = request.GET.get('district', '')
#         ward = request.GET.get('ward', '')
#         note = request.GET.get('note', '')
#         payment_method = request.GET.get('payment_method')
#
#         if record_id:
#             self.update_lead_address_database(record_id, street)
#             self.update_lead_address_crm(record_id, street, date, city, district, ward)
#             return payment_method
#         else:
#             logger.exception('cod no record id')
#             raise ValueError('no record id')
#
#     @staticmethod
#     def update_lead_package(lead, membership, order_info={}):
#         try:
#             if lead.membership != membership:
#                 # zoho.update_crm_field_lead(lead.CRMID, 'Package', membership)
#                 zoho.update_crm_fields(lead.CRMID, order_info, _type="LEAD")
#                 lead.membership = membership
#                 # TODO update when update module lead
#                 lead.save()
#         except:
#             pass
#
#     @staticmethod
#     def validate_form(phone, name):
#         # ------------ Validate Form ----------
#         message = []
#         validate_status = True
#         if len(name) == 0:
#             validate_status = False
#             message.append('empty_name')
#         elif len(name) > 80:
#             validate_status = False
#             message.append('max_name')
#         if not re.match(r"^[+]*[(]{0,1}[0-9]{1,4}[)]{0,1}[-\s\./0-9]*$", phone):
#             validate_status = False
#             message.append('wrong_phone_format')
#
#         return {'status': validate_status, 'message': message}
#
#     @staticmethod
#     def get_stripe_token(*args, **kwargs):
#         return payment_portal.get_stripe_token(*args, **kwargs)
#
#     # @staticmethod
#     def generate_lottery_code(self, lead_id, deal_email, deal_name):
#         # TODO: remove after event finish
#         lead_info = zoho.get_lead_by_lead_id(lead_id)
#         if lead_info:
#             try:
#                 json_data = json.loads(lead_info)["data"][0]
#                 invite_id = json_data.get('invite_id')
#                 if invite_id:
#                     referral_data = CampaignK12Registration.get_by_invite_id(invite_id)
#                     if referral_data:
#                         entry = CampaignK12EntryIDs.filter_update(deal_email, deal_name, referral_data)
#                         # entry, _ = CampaignK12EntryIDs.get_or_create(deal_email=deal_email, deal_name=deal_name, camp_email_reg=referral_data)
#                         referral_data.referrals_count += 1
#                         referral_data.save()
#                         data_email = {
#                             "email": referral_data.email,
#                             "name": referral_data.deal_name if referral_data.deal_name else referral_data.email,
#                             "referrals_count": referral_data.referrals_count,
#                             "invite_id": referral_data.invite_id,
#                             "entry_id": entry.entry_id
#                         }
#                         self.send_email_entry(data_email)
#             except Exception:
#                 logger.exception(f'no lead {lead_id} info')
#
#     @staticmethod
#     def send_email_entry(data):
#         plaintext = get_template(f'emails/campaign/k12/entries.txt')
#         email_subject = f'{data["name"]} ơi, Bạn vừa nhận thêm 1 mã dự thưởng từ chương trình giới thiệu học viên "ELSA For Students"'
#         template = f'emails/campaign/k12/entries.html'
#         htmly = get_template(template)
#         text_content = plaintext.render(data)
#         html_content = htmly.render(data)
#         email.send_mail_v2_async(
#             [parse.unquote(data['email'])], email_subject, text_content, html_content,
#             tracking_category=('K12 entry lottery',)
#         )
#
#
# class BasePaymentView(BaseView, s3.Converter):
#     gsheet_client = None
#     email_template_folder = 'emails'
#     to_email = 'cs@elsanow.io'
#     method = PAYPAL_METHOD
#
#     @pf.run_async_in_thread
#     def handle_mark_used_gotit_voucher(self, voucher, bill_number, total_bill):
#         try:
#             GotitDiscountCode.mark_used(code=voucher)
#         except Exception as e:
#             logger.exception(f"Got It discount code mark used {voucher}")
#         gotit_mark_used_voucher(voucher=voucher, bill_number=bill_number, total_bill=total_bill)
#
#     @pf.run_async_in_thread
#     def handle_mark_used_sodexo_vouchers(self, vouchers_str, bill_number):
#         vouchers = vouchers_str.split(',')
#         try:
#             for voucher in vouchers:
#                 SodexotDiscountCode.mark_used(code=voucher)
#         except Exception as e:
#             logger.exception(f"Sodexo discount code mark used {vouchers_str}")
#         sodexo_mark_used_vouchers(vouchers, bill_number)
#
#     def mark_used_external_voucher(self, external_vouchers, order_no, amount):
#         for val in external_vouchers:
#             if val['provider'] == 'gotit' and len(val['vouchers']) > 0:
#                 for voucher in val['vouchers']:
#                     if voucher['valid']:
#                         self.handle_mark_used_gotit_voucher(voucher=voucher['voucher'],
#                                                             bill_number=order_no,
#                                                             total_bill=amount)
#             elif val['provider'] == 'sodexo' and len(val['vouchers']) > 0:
#                 self.handle_mark_used_sodexo_vouchers(vouchers_str=val['vouchers_str'],
#                                                       bill_number=order_no)
#
#     def success_payment(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
#                         lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
#                         method, payment_info):
#         # TODO: use this function for paypal
#         try:
#             voucher_created = self.check_voucher_created(order_no)
#         except Exception as e:
#             logger.exception("check_voucher_created {}".format(order_no))
#             voucher_created = False
#
#         if not voucher_created:
#             ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
#             if currency.lower() == 'vnd':
#                 vnd_amount = amount
#             else:
#                 vnd_amount = self.convert_usd_to_vnd(usd_amount)
#
#             external_vouchers = []
#             if currency.lower() == 'vnd' and vnd_amount:
#                 external_vouchers = payment_info.get('data_order', {}).get('check_external_vouchers', [])
#
#             if len(external_vouchers) > 0:
#                 self.mark_used_external_voucher(external_vouchers=external_vouchers, order_no=order_no, amount=vnd_amount)
#                 total_external_amount = sum([val['total_amount'] for val in external_vouchers])
#                 # get amount before discount
#                 before_external_voucher_vnd_amount = int(vnd_amount) + int(total_external_amount)
#                 before_external_voucher_ratio, before_external_voucher_usd_amount = self.ratio_convert_to_usd(before_external_voucher_vnd_amount, currency)
#                 before_external_voucher_amount = before_external_voucher_vnd_amount
#             else:
#                 before_external_voucher_usd_amount = usd_amount
#                 before_external_voucher_vnd_amount = vnd_amount
#                 before_external_voucher_amount = amount
#
#             discount_percent = self.get_discount_percent(discount_code, currency, before_external_voucher_amount, membership)
#             if not discount_code:
#                 discount_code = 'TELVI'
#             self.code_applied(price_reducing_code)
#             discount_second = DiscountSecond(price_reducing_code)
#             discount_second.mark_unique_code_used(membership=membership, method=method,
#                                                   price=amount, prefix=discount_code, lead_source=lead_source)
#
#             voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code,
#                                                  before_external_voucher_usd_amount, price_reducing_code=price_reducing_code,
#                                                  method=method.lower(), lead_source='', discount_second=discount_second)
#             lang = 'vi' if customer_country == 'VN' else 'en'
#             if len(list(voucher_dict.keys())) > 1:
#                 voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang=lang)
#             else:
#                 voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang=lang)
#
#             self.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code),
#                                   str(membership))
#             now = datetime.datetime.now()
#             formatted_date = now.strftime("%Y-%m-%d")
#             month = now.strftime("%m")
#             _membership_amount = usd_amount
#
#             if discount_code == 'SUBSCRIPT':
#                 # auto redeem
#                 self.auto_redeem(crm_id, voucher_dict, order_no, membership)
#             else:
#                 self.send_email(customer_name, customer_email, voucher_list,
#                                 discount_code, customer_country,
#                                 **self.bonus(price_reducing_code, membership=membership))
#                 if phone and customer_country == 'VN':
#                     for _membership, _voucher_list in voucher_dict.items():
#                         fpt.send_to_fpt(customer_name, customer_email, _voucher_list,
#                                         phone, str(_membership), method)
#
#             multi_membership = MultiMembership()
#             package_dict = multi_membership.get_package_dict(membership=membership,
#                                                              discount_code=discount_code,
#                                                              currency=currency,
#                                                              price_reducing_code=price_reducing_code,
#                                                              voucher_dict=voucher_dict,
#                                                              external_vouchers=external_vouchers,
#                                                              )
#
#             if method in settings.NON_VIETNAMESE_METHODS:
#                 self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
#                                                  membership, _membership_amount, formatted_date=formatted_date, device=device,
#                                                  price_reducing_code=price_reducing_code, method=method, package_dict=package_dict,
#                                                  lead_source=lead_source)
#                 self.post_to_gsheet_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
#                                            membership, _membership_amount, formatted_date=formatted_date, device=device,
#                                            price_reducing_code=price_reducing_code, method=method, package_dict=package_dict,
#                                            lead_source=lead_source)
#             else:
#                 self.post_to_rev_tracking_vietnam(crm_id, discount_percent, voucher_list, customer_email, discount_code,
#                                                   membership, _membership_amount, device, phone, method,
#                                                   formatted_date=formatted_date, month=month,
#                                                   price_reducing_code=price_reducing_code, package_dict=package_dict,
#                                                   lead_source=lead_source, order_id=order_no)
#                 self.post_to_gsheet_vietnam(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
#                                             str(membership), _membership_amount, device, phone, method,
#                                             formatted_date=formatted_date, month=month,
#                                             price_reducing_code=price_reducing_code, package_dict=package_dict,
#                                             lead_source=lead_source, order_id=order_no)
#
#             self.save_payment(crm_id, lead_source, method.lower(),
#                               user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
#                                          'type': _type, 'country': customer_country},
#                               payment_info=payment_info,
#                               discount_info={'voucher': voucher_list, 'membership': membership,
#                                              'amount': amount, 'currency': currency,
#                                              'discount_code': discount_code,
#                                              'price_reducing_code': price_reducing_code,
#                                              'vnd': vnd_amount,
#                                              'usd': usd_amount,
#                                              'usd_ratio': ratio,
#                                              },
#                               campaign_info={})
#             if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
#                 if _type == 'DEAL':
#                     zoho.update_payment_deal_on_zoho(crm_id, voucher_list, method)
#                 else:
#                     # TODO: hook to K12, remove after event finish
#                     if lead_source == 'LPK12-6710':
#                         self.generate_lottery_code(lead_id=crm_id, deal_email=customer_email, deal_name=customer_name)
#                     # TODO: update vnd_amount to before reduce by external vouchers
#                     zoho.convert_lead_to_deal(crm_id, method, before_external_voucher_vnd_amount,
#                                               customer_name, voucher_list,
#                                               price_reducing_code=price_reducing_code)
#             return voucher_list
#
#         return self.get_voucher_list(order_no)
#
#     def success_payment_stripe_sub(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
#                                    lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
#                                    method, payment_info):
#         voucher_list = ['subscription']  # for subscription we dont need voucher
#         now = datetime.datetime.now()
#         formatted_date = now.strftime("%Y-%m-%d")
#         ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
#         if currency.lower() == 'vnd':
#             vnd_amount = amount
#         else:
#             vnd_amount = self.convert_usd_to_vnd(usd_amount)
#         discount_percent = self.get_stripe_discount_percent(discount_code, currency, amount, membership)
#         _membership_amount = usd_amount
#         package_dict = {
#             membership: {
#                 'quantity': quantity,
#                 'amount': amount,
#                 'currency': currency,
#                 'vouchers': voucher_list,
#                 'usd': usd_amount,
#                 'usd_ratio': ratio
#             }
#         }
#         self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
#                                          membership, _membership_amount, formatted_date=formatted_date, device=device,
#                                          price_reducing_code=price_reducing_code, method=method, lead_source=lead_source,
#                                          package_dict=package_dict, )
#         self.post_to_gsheet_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
#                                    membership, _membership_amount, formatted_date=formatted_date, device=device,
#                                    price_reducing_code=price_reducing_code, method=method, lead_source=lead_source,
#                                    package_dict=package_dict, )
#         self.save_payment(crm_id, lead_source, method.lower(),
#                           user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
#                                      'type': _type, 'country': customer_country},
#                           payment_info={'data': payment_info},
#                           discount_info={'voucher': voucher_list, 'membership': membership,
#                                          'amount': amount, 'currency': currency,
#                                          'discount_code': discount_code,
#                                          'price_reducing_code': price_reducing_code,
#                                          'vnd': vnd_amount,
#                                          'usd': usd_amount,
#                                          'usd_ratio': ratio,
#                                          },
#                           campaign_info={})
#
#     def auto_redeem(self, crm_id, voucher_dict, order_id, membership):
#         try:
#             data = None
#             if order_id is not None:
#                 data = Subscription.get(order_id=order_id)
#                 if data is None:
#                     # Vietnam subscription: Subscription record was created before the user is redirected to payment
#                     # page so there is no order_id
#                     data = Subscription.get(crm_id=crm_id, is_success=False, membership=membership)
#
#             if data is None:
#                 email.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem', f"Can't find auto_redeem with [crm_id] {crm_id}, [membership] {membership}, [order_id] {order_id}")
#                 # check if wrong membership
#                 data = Subscription.get(crm_id=crm_id, is_success=False)
#                 if data is not None:
#                     # clone the exists and continue
#                     logger.warning(f'find auto redeem [order_id] {order_id} [crm_id] {crm_id} with wrong [membership] {membership} [current_membership] {data.membership}')
#                     data = Subscription.clone(data)
#                     data.membership = membership
#
#             flag = False
#             if data is not None:
#                 voucher_code = voucher_dict[membership]
#                 if len(voucher_code) > 0:
#                     voucher_code = voucher_code[0]
#                     json_data = data.data
#                     user_ip = json_data.get('user_ip')
#                     session_token = json_data.get('session_token')
#                     if len(user_ip) > 0 and len(session_token) > 0:
#                         response = handle_redeem(voucher_code,
#                                                  user_ip=json_data.get('user_ip'),
#                                                  session_token=json_data.get('session_token'))
#                         data.order_id = order_id
#                         if response is None:
#                             data.reason = 'Service is not available'
#                         elif 200 <= response.status_code < 300:
#                             json_data['session_token'] = ''
#                             data.is_success = True
#                             data.voucher_code = voucher_code
#                             data.reason = ''
#                             data.data = json_data
#                             flag = True
#                         else:
#                             logger.info(f'auto redeem failed [{response.status_code}] {response.text}')
#                             data.reason = f'text: {response.text} - status_code {response.status_code}'
#                     else:
#                         data.reason = 'No session_token or user_ip'
#                 else:
#                     data.reason = 'No voucher_code'
#                 data.save()
#                 logger.info(f'apply auto redeem [crm_id] {crm_id} [voucher_dict] {voucher_dict} [order_id] {order_id} [package] {membership} [status] {flag} [reason] {data.reason}')
#             return flag
#         except Exception as e:
#             email.send_mail_async(settings.ADMIN_MAILS, 'auto_redeem', f'Error: {e}')
#             logger.exception(f'auto redeem [crm_id] {crm_id} [membership] {membership} [order_id] {order_id}: {str(e)}')
#             return False
#
#     def wait_for_auto_redeem(self, order_id):
#         count = 0
#         while True:
#             try:
#                 is_success = self.check_auto_redeem_success(order_id)
#             except:
#                 is_success = False
#             if is_success:
#                 break
#             else:
#                 count += 1
#                 if count > 30:
#                     raise ValueError('Timeout')
#                 time.sleep(1)
#
#     def check_auto_redeem_success(self, order_id):
#         data = Subscription.get(order_id=order_id)
#         if data is not None:
#             return data.is_success
#         else:
#             return False
#
#     def get_fail_template(self, customer_country):
#         if customer_country == 'VN':
#             page_template = 'pages/paypal-vn.html'
#         elif customer_country == 'JP':
#             page_template = 'pages/paypal-jp.html'
#         elif customer_country == 'TH':
#             page_template = 'pages/paypal-th.html'
#         else:
#             page_template = 'pages/paypal.html'
#         return page_template
#
#     def get_template(self, customer_country):
#         if customer_country == 'VN':
#             page_template = 'pages/payment/new-vn.html'
#         elif customer_country == 'JP':
#             page_template = 'pages/payment/new-jp.html'
#         elif customer_country == 'TH':
#             page_template = 'pages/payment/new-th.html'
#         else:
#             page_template = 'pages/payment/new-en.html'
#         return page_template
#
#     @staticmethod
#     def get_stripe_discount_percent(discount_code, currency, amount, membership):
#         try:
#             price = DiscountFirst(discount_code, currency).get(membership)
#             if amount == price.get('first_cycle_price', 0):
#                 return price.get('first_cycle_percent', 0)
#             elif amount == price.get('discount_price', 0):
#                 return price.get('discount_percent', 0)
#             else:
#                 return 0
#         except:
#             logger.exception('get_discount_info')
#             return 0
#
#     @staticmethod
#     def get_discount_percent(discount_code, currency, amt, membership):
#         try:
#             return DiscountFirst(discount_code, currency).re_calulate_discount(amt, membership)
#         except:
#             logger.exception('get_discount_percent')
#             if membership == 'lifetime_membership':
#                 return 78.47
#             elif membership == 'one_year_credit':
#                 return 12.65
#             elif membership == 'six_months_credit':
#                 return 10
#             elif membership == 'three_months_credit':
#                 return 0
#             elif membership == 'one_month_credit':
#                 return 0
#             elif membership == 'two_years_credit':
#                 return 29
#
#     @staticmethod
#     def conditions():
#         """For email template"""
#         return interval.conditions.generate_condition()
#
#     @staticmethod
#     def raffle(email):
#         """For email template"""
#         return interval.conditions.raffle(email)
#
#     @staticmethod
#     def bonus(price_reducing_code, membership=''):
#         """For email template"""
#         return discount.bonus(price_reducing_code, membership)
#
#     # remove this when event expired on 30/04/2021
#     # def send_mail_coupon_fpt(self, to_list, to_email):
#     #     coupon_interval = interval.Interval('coupon_fpt', '24/3/2021', '30/04/2021')
#     #     if not coupon_interval.is_valid():
#     #         return
#     #     try:
#     #         coupon_instance = CouponCodeFpt.get_coupon_instance()
#     #         if coupon_instance:
#     #             if coupon_instance.type_code == 'coupon':
#     #                 subject = '[ELSAxFPT] QUÀ TẶNG GIẢM 20% GÓI FPT PLAY'
#     #                 htmly = get_template(f'{self.email_template_folder}/coupon-fpt.html')
#     #             else:
#     #                 htmly = get_template(f'{self.email_template_folder}/gift-fpt.html')
#     #                 subject = '[ELSAxFPT] QUÀ TẶNG SỬ DỤNG GÓI FPT PLAY 1 THÁNG'
#     #             from_email = settings.EMAIL_HOST_USER
#     #             d = {'coupon_code': coupon_instance.code, 'customer_email': to_email}
#     #             html_content = htmly.render(d)
#     #             email.send_mail_v2_async(to_list, subject, html_content, html_content)
#     #     except:
#     #         pass
#
#     def send_email(self, name, to_email, voucher_list, discount_code, country, **kwargs):
#         try:
#             if country == 'VN':
#                 plaintext = get_template(f'{self.email_template_folder}/voucher-vn.txt')
#                 htmly = get_template(f'{self.email_template_folder}/voucher-vn.html')
#             elif country == 'JP':
#                 plaintext = get_template(f'{self.email_template_folder}/voucher-jp.txt')
#                 htmly = get_template(f'{self.email_template_folder}/voucher-jp.html')
#             else:
#                 plaintext = get_template(f'{self.email_template_folder}/voucher-en.txt')
#                 htmly = get_template(f'{self.email_template_folder}/voucher-en.html')
#
#             d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email,
#                  **kwargs, **self.conditions(), **self.raffle(to_email)}
#
#             subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
#             to_list = [parse.unquote(to_email), self.to_email]
#             text_content = plaintext.render(d)
#             html_content = htmly.render(d)
#             email.send_mail_v2_async(to_list, subject, text_content, html_content)
#             # remove this when event expired on 30/04/2021
#             # if country == 'VN':
#             #     self.send_mail_coupon_fpt(to_list, to_email)
#
#         except Exception as e:
#             logger.exception("Send Email failed")
#
#     def send_email_sub_stripe(self, name, to_email, template, subject, **kwargs):
#         try:
#             plaintext = get_template(f'{self.email_template_folder}/{template}.txt')
#             htmly = get_template(f'{self.email_template_folder}/{template}.html')
#
#             d = {'name': name, 'customer_email': to_email,
#                  **kwargs, **self.conditions(), **self.raffle(to_email)}
#
#             subject, from_email = subject, settings.EMAIL_HOST_USER
#             to_list = [parse.unquote(to_email), self.to_email]
#             text_content = plaintext.render(d)
#             html_content = htmly.render(d)
#             email.send_mail_v2_async(to_list, subject, text_content, html_content)
#         except Exception as e:
#             logger.exception("Send Email failed")
#
#     def post_to_dynamodb(self, tx, discount_percent, voucher_list, customer_email, discount_code, membership):
#         voucher_util.post_to_dynamodb(tx, discount_percent, voucher_list, customer_email, discount_code, membership)
#
#     def get_voucher_list(self, tx):
#         return voucher_util.get_voucher_list(tx)
#
#     # def get_voucher_dict(self, tx):
#     #     return voucher_util.get_voucher_dict(tx)
#
#     def check_voucher_created(self, tx):
#         return voucher_util.check_voucher_created(tx)
#
#     def wait_for_voucher(self, tx):
#         return voucher_util.wait_for_voucher(tx)
#
#     # def get_voucher_json(self, membership, quantity, discount_percent, discount_code, amt):
#     #     return voucher_util.get_voucher_json(membership, quantity, discount_percent, discount_code, amt)
#
#     # @pf.run_async_in_thread  # to avoid customers have to wait to long
#     # @pf.exception_catch  # to stop raising exception
#     # @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     # @pf.create_exception_log_decorator(logger=logger,
#     #                                    pre_message='Exception while working with gsheet',
#     #                                    pos_message='TODO: manual re-run the above function')
#     # @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     # def post_to_rev_tracking(self, *args, **kwargs):
#     #     if self.method == PAYPAL_METHOD:
#     #         gsheet.post_to_rev_tracking_paypal(*args, **kwargs)
#     #     else:
#     #         gsheet.post_to_rev_tracking_payoo(*args, **kwargs)
#
#     @pf.run_async_in_thread  # to avoid customers have to wait to long
#     @pf.exception_catch  # to stop raising exception
#     @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     @pf.create_exception_log_decorator(logger=logger,
#                                        pre_message='Exception while working with gsheet',
#                                        pos_message='TODO: manual re-run the above function')
#     @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     def post_to_rev_tracking_global(self, *args, **kwargs):
#         gsheet.post_to_rev_tracking_paypal(*args, **kwargs)
#
#     @pf.run_async_in_thread  # to avoid customers have to wait to long
#     @pf.exception_catch  # to stop raising exception
#     @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     @pf.create_exception_log_decorator(logger=logger,
#                                        pre_message='Exception while working with gsheet',
#                                        pos_message='TODO: manual re-run the above function')
#     @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     def post_to_rev_tracking_vietnam(self, *args, **kwargs):
#         gsheet.post_to_rev_tracking_payoo(*args, **kwargs)
#
#     # @pf.run_async_in_thread  # to avoid customers have to wait to long
#     # @pf.exception_catch  # to stop raising exception
#     # @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     # @pf.create_exception_log_decorator(logger=logger,
#     #                                    pre_message='Exception while working with gsheet',
#     #                                    pos_message='TODO: manual re-run the above function')
#     # @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     # def post_to_gxsheet(self, *args, **kwargs):
#     #     if self.method == PAYPAL_METHOD:
#     #         gsheet.post_to_gsheet_paypal(*args, **kwargs)
#     #     else:
#     #         gsheet.post_to_gsheet_payoo(*args, **kwargs)
#
#     @pf.run_async_in_thread  # to avoid customers have to wait to long
#     @pf.exception_catch  # to stop raising exception
#     @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     @pf.create_exception_log_decorator(logger=logger,
#                                        pre_message='Exception while working with gsheet',
#                                        pos_message='TODO: manual re-run the above function')
#     @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     def post_to_gsheet_global(self, *args, **kwargs):
#         gsheet.post_to_gsheet_paypal(*args, **kwargs)
#
#     @pf.run_async_in_thread  # to avoid customers have to wait to long
#     @pf.exception_catch  # to stop raising exception
#     @pf.create_exception_email_notify_decorator(from_email=settings.EMAIL_HOST_USER, to_emails=settings.ADMIN_MAILS)
#     @pf.create_exception_log_decorator(logger=logger,
#                                        pre_message='Exception while working with gsheet',
#                                        pos_message='TODO: manual re-run the above function')
#     @pf.create_exception_catch_decorator(custom_exception=PostToGoogleSheetError)
#     def post_to_gsheet_vietnam(self, *args, **kwargs):
#         gsheet.post_to_gsheet_payoo(*args, **kwargs)
#
#     @staticmethod
#     def gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, method='', price_reducing_code='',
#                          discount_second=None, lead_source=''):
#         prefix = discount_code
#         if method == settings.STRIPE_METHOD:
#             voucher_dict = {}
#         else:
#             voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, prefix, amt)
#         buy1get1 = BUY1GET1.check_buy1get1(discount_code, membership, quantity, method=method)
#         prefix = gsheet.modify_prefix(prefix, method=method)
#         for item in buy1get1:
#             if item['membership'] not in voucher_dict:
#                 voucher_dict.update(voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0))
#             else:
#                 _voucher_dict = voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0)
#                 voucher_dict[item['membership']].extend(
#                     _voucher_dict[item['membership']]
#                 )
#         # TODO: check buy_one_get_one for price_reducing_code
#         if not discount_second:
#             discount_second = DiscountSecond(price_reducing_code)
#         if discount_second.available:
#             _membership_bogo = getattr(discount_second.calculating_code, membership.replace('credit', 'bogo').replace('membership', 'bogo'), '')
#             if _membership_bogo:
#                 logger.info(f'Apply buy {membership} get {_membership_bogo} for DiscountSecond {price_reducing_code}')
#                 memberships_bogo = [x.strip() for x in _membership_bogo.split(',')]
#                 for membership_bogo in memberships_bogo:
#                     if membership_bogo in PACKAGES:
#                         if membership_bogo not in voucher_dict:
#                             voucher_dict.update(voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0))
#                         else:
#                             _voucher_dict = voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0)
#                             voucher_dict[membership_bogo].extend(_voucher_dict[membership_bogo])
#                     else:
#                         re_check = re.match('^(TELVIOXFORD)|(BDOXFORD)', membership_bogo)
#                         if re_check:
#                             _num = re_check.end()
#                             _OXFORD_MEMBERSHIP_TYPE = 'lifetime_membership'
#                             _OXFORD_VOUCHER_KEY = 'Oxford'
#                             if len(membership_bogo) > _num and membership_bogo[_num] in OXFORD_BOOKS:
#                                 _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]
#                             elif len(membership_bogo) > _num + 2 and membership_bogo[_num:_num + 3] in OXFORD_BOOKS:
#                                 _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]
#
#                             _voucher_dict = voucher_util.gen_voucher_list(_OXFORD_MEMBERSHIP_TYPE, 1, 100, membership_bogo, 0)
#                             if _OXFORD_VOUCHER_KEY not in voucher_dict:
#                                 voucher_dict[_OXFORD_VOUCHER_KEY] = _voucher_dict[_OXFORD_MEMBERSHIP_TYPE]
#                             else:
#                                 voucher_dict[_OXFORD_VOUCHER_KEY].extend(_voucher_dict[_OXFORD_MEMBERSHIP_TYPE])
#
#         return voucher_dict
#
#     @staticmethod
#     def translate(membership, lang):
#         return ORDER_DESCRIPTION.get(lang, {}).get(membership, membership.replace('_', ' '))
#
#     @staticmethod
#     def list_from_dict(data, add_membership_info=False, lang='en'):
#         if type(data) is dict:
#             if not add_membership_info:
#                 return list(flatten(data.values()))
#             else:
#                 data_new = []
#                 for key, value in data.items():
#                     if type(value) in (list, tuple):
#                         data_new.extend([f'{v} ({BasePaymentView.translate(key, lang)})' for v in value])
#                     else:
#                         data_new.extend([f'{value} ({BasePaymentView.translate(key, lang)})'])
#                 return data_new
#         else:
#             return data
#
#     # TODO: decide to use this function or not
#     # def save_voucher(self, order_no, crm_id, membership, voucher_list, customer_email, discount_code, discount_percent,
#     #                  price_reducing_code, device, phone, _membership_amount, method):
#     #     now = datetime.datetime.now()
#     #     formatted_date = now.strftime("%Y-%m-%d")
#     #     month = now.strftime("%m")
#     #     self.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code), str(membership))
#     #     multi_membership = MultiMembership()
#     #     package_dict = multi_membership.get_package_dict(membership=membership,
#     #                                                      discount_code=discount_code,
#     #                                                      currency='usd',
#     #                                                      price_reducing_code=price_reducing_code)
#     #     # payoo - momo
#     #     if method.lower() in ('momo', 'payoo'):
#     #         self.post_to_rev_tracking(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
#     #                                   str(membership), _membership_amount, device, phone, method=method.upper(),
#     #                                   formatted_date=formatted_date, month=month,
#     #                                   price_reducing_code=price_reducing_code, package_dict=package_dict)
#     #         self.post_to_gsheet(crm_id, discount_percent, voucher_list, customer_email, str(discount_code),
#     #                             str(membership), _membership_amount, device, phone, method=method.upper(),
#     #                             formatted_date=formatted_date, month=month,
#     #                             price_reducing_code=price_reducing_code, package_dict=package_dict)
#     #
#     #     else:
#     #         # paypal
#     #         self.post_to_rev_tracking(order_no, discount_percent, voucher_list, customer_email, discount_code,
#     #                                   membership, _membership_amount, formatted_date=formatted_date, device=device,
#     #                                   price_reducing_code=price_reducing_code, package_dict=package_dict)
#     #         self.post_to_gsheet(order_no, discount_percent, voucher_list, customer_email, discount_code,
#     #                             membership, _membership_amount, formatted_date=formatted_date, device=device,
#     #                             price_reducing_code=price_reducing_code, package_dict=package_dict)
#     #     gsheet.special_sheets(membership, voucher_list, customer_email, discount_code, _membership_amount,
#     #                           discount_percent, formatted_date=formatted_date, price_reducing_code=price_reducing_code)
#
#     @pf.run_async_in_thread
#     def save_payment(self, crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info):
#         logger.info(f'save_payment crm_id={crm_id}, lead_source={lead_source}, method={method}, user_info={user_info},'
#                     f'payment_info={payment_info}, discount_info={discount_info}, campaign_info={campaign_info}')
#         try:
#             lead_id = crm_id
#             if user_info.get('type') == 'DEAL':
#                 lead_id = campaign_info.get('lead_id', '')
#                 if not lead_id:
#                     lead_id = zoho.get_lead_from_deal_zoho(record_id=crm_id)
#                     campaign_info['lead_id'] = lead_id
#             web_tracking_lead_source = campaign_info.get('web_tracking_lead_source', '')
#             if not web_tracking_lead_source:
#                 web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
#                 campaign_info['web_tracking_lead_source'] = web_tracking_lead_source
#             if web_tracking_lead_source.startswith('REFERRAL_'):
#                 referral_id = web_tracking_lead_source[9:]
#                 campaign_info['lead_source'] = 'REFERRAL'
#                 campaign_info['referral_id'] = referral_id
#                 try:
#                     referral_link = Referral.get_referral_link(referral_id)
#                     ReferralPayment.new(crm_id=crm_id, referral_id=referral_id,
#                                         email=user_info.get('email'), phone=user_info.get('phone'),
#                                         membership=discount_info.get('membership'),
#                                         amount=discount_info.get('amount'),
#                                         currency=discount_info.get('currency', 'USD'),
#                                         voucher=discount_info.get('voucher', [''])[0],
#                                         referral_link=referral_link,
#                                         )
#                 except:
#                     logger.error('saving referral payment fail')
#             user_info['crm_id'] = crm_id
#             payment_info['method'] = method
#             if user_info.get('type') == 'DEAL' and method.lower() == 'cod':
#                 # one deal one payment
#                 SuccessPayment.update_or_create(crm_id=crm_id, lead_source=lead_source, method=method, user_info=user_info,
#                                                 discount_info=discount_info, payment_info=payment_info,
#                                                 campaign_info=campaign_info)
#             else:
#                 SuccessPayment.new(crm_id=crm_id, lead_source=lead_source, method=method, user_info=user_info,
#                                    discount_info=discount_info, payment_info=payment_info,
#                                    campaign_info=campaign_info)
#             # Send data to direct-sales server
#             send_data_to_dsm_server(crm_id=crm_id, lead_source=lead_source, method=method.lower(),
#                                     user_info=user_info, discount_info=discount_info)
#
#             # For VN only
#             membership = discount_info.get('membership', '')
#             discount_code = discount_info.get('discount_code', '')
#             price_reducing_code = discount_info.get('price_reducing_code', '')
#             # discount_first = DiscountFirst(discount_info.get('discount_code'), 'vnd')
#             price = float(discount_info.get('vnd', 0))
#             if not price:
#                 price = self.convert_usd_to_vnd(discount_info.get('amount'))
#             # discount_price, list_price = discount_first.get_price_info(None, membership)
#
#             vat = OrderVAT.get(crm_id)
#             if vat is None:
#                 vat = OrderVAT.get(lead_id)
#
#             if vat is not None and not vat.is_tracked:
#                 try:
#                     payment_method = user_info.get('cod_partner') if method == 'cod' else method
#                     now = datetime.datetime.now()
#                     formatted_date = now.strftime("%Y-%m-%d")
#                     multi_membership = MultiMembership()
#                     package_dict = multi_membership.get_package_dict(membership=membership,
#                                                                      discount_code=discount_code,
#                                                                      currency='vnd',
#                                                                      price_reducing_code=price_reducing_code,
#                                                                      convert_to_usd=False)
#                     # print(f'package_dict: {package_dict}')
#                     gsheet.post_to_tracking_vat(vat_address=vat.address,
#                                                 vat_company=vat.company,
#                                                 vat_email=vat.email,
#                                                 vat_name=vat.name,
#                                                 vat_number=vat.number,
#                                                 payment_method=payment_method,
#                                                 membership=membership,
#                                                 base_price=price,
#                                                 quantity=1,
#                                                 total_price=price,
#                                                 deal_date=formatted_date,
#                                                 package_dict=package_dict
#                                                 )
#                     vat.is_tracked = True
#                     vat.save()
#                 except:
#                     logger.error('post_to_tracking_vat fail')
#
#             _discount = self.get_discount_percent(discount_info.get('discount_code'), 'vnd', price, membership)
#             payment_info = {
#                 'membership': membership,
#                 'price': price,
#                 'discount': _discount,
#                 'phone': user_info.get('phone'),
#                 'name': user_info.get('name'),
#                 'email': user_info.get('email'),
#             }
#             Affiliate.postback(lead_source, web_tracking_lead_source, lead_id, payment_info, method=method.upper()
#                                , close='won')
#             logger.info(f'save_payment finish')
#         except Exception as eee:
#             email.send_mail(settings.ADMIN_MAILS, 'Success payment saving', f'Error: {eee}')
#             logger.exception('save_payment')
#             raise
#
#
# class MultiMembership:
#     """
#     History
#     - First version:
#     + support string format: 2 x lifetime_membership and 3 x one_year_credit ...
#     + Break string membership to dict format: {'lifetime_membership' : 2, 'one_year_credit': 3}
#     - TODO: Support dict membership input
#     """
#
#     @staticmethod
#     def get_base_amount_single(membership, *args, **kwargs):
#         return BaseView().get_first_discount_amount_and_description(membership, *args, **kwargs)
#
#     @staticmethod
#     def break_memberships(membership):
#         _memberships = membership.split(' and ')
#         memberships = {}
#         for _ in _memberships:
#             info = _.split(' x ')
#             number, name = info if len(info) > 1 else (1, info[0])
#             memberships[name] = int(number)
#         return memberships
#
#     @staticmethod
#     def join_memberships(memberships):
#         return ' and '.join(
#             [f'{memberships[name]} x {name}' for name in memberships if memberships[name]])
#
#     def get_discount_percent(self, discount_code, currency, amt, membership):
#         return self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)['discount_percent']
#
#     def get_first_discount_multiple_membership_info_dict(self, membership, discount_code='', currency=''):
#         memberships = self.break_memberships(membership)
#         discount_first = DiscountFirst(discount_code, currency)
#         result = {}
#         for name in memberships:
#             membership_discount_first = discount_first.get(name)
#             result[name] = membership_discount_first
#         quantity = sum(memberships.values())
#         if quantity > 1:
#             order_description = ' and '.join(
#                 [f'{memberships[name]} x {result[name]["order_description"]}' for name in memberships if memberships[name]])
#             order_description_short = ' and '.join(
#                 [f'{memberships[name]} x {result[name]["order_description_short"]}' for name in memberships if memberships[name]])
#         else:
#             for name in memberships:
#                 order_description = result[name]["order_description"]
#                 order_description_short = result[name]["order_description_short"]
#         discount_payoo_momo = 0
#         discount_price = sum([result[name]["discount_price"] * memberships[name] for name in memberships]) + discount_payoo_momo
#         base_price = sum([result[name]["base_price"] * memberships[name] for name in memberships])
#         usd = sum([result[name]["usd"] * memberships[name] for name in memberships])
#         base_usd = sum([result[name]["base_usd"] * memberships[name] for name in memberships])
#         discount_percent = 100 - round(discount_price * 100 / base_price)
#         return {
#             'currency': membership_discount_first['currency'],
#             'membership': membership,
#             'order_description': order_description,
#             'base_price': base_price,
#             'discount_percent': discount_percent,
#             'discount_price': discount_price,
#             'order_description_short': order_description_short,
#             'usd': usd,
#             'base_usd': base_usd,
#         }
#
#     def get_first_discount_amount_and_description(self, membership, discount_code='', currency=''):
#         _ = self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)
#         if currency == 'usd':
#             return _['order_description'], _['usd']
#         return _['order_description'], _['discount_price']
#
#     # def get_amount_discount_by_payment_method(self, membership, discount_code='', currency=''):
#     #     memberships = self.break_memberships(membership)
#     #     result = {}
#     #     discount_payoo_momo = 0
#     #     for name in memberships:
#     #         order_description, amount_order = self.get_base_amount_single(name, discount_code=discount_code, currency=currency)
#     #         result[name] = (order_description, amount_order)
#     #         # if name in ('one_year_credit', 'lifetime_membership'):
#     #         #     discount_payoo_momo = -30000
#     #     if sum(memberships.values()) > 1:
#     #         order_description = ' + '.join(
#     #             [f'{memberships[name]} x {result[name][0]}' for name in memberships if memberships[name]])
#     #     else:
#     #         for name in memberships:
#     #             order_description = result[name][0]
#     #     amount_order = sum([result[name][1] * memberships[name] for name in memberships]) + discount_payoo_momo
#     #
#     #     return order_description, amount_order
#
#     def get_amount_dict(self, membership, discount_code, currency):
#         memberships = self.break_memberships(membership)
#         amount_dict = {}
#
#         for name in memberships:
#             order_description, amount_per_package = self.get_base_amount_single(name,
#                                                                                 discount_code=discount_code,
#                                                                                 currency=currency)
#             amount_dict[name] = amount_per_package
#
#         return amount_dict
#
#     def get_package_dict(self, membership, discount_code, currency, price_reducing_code='', voucher_dict=None, convert_to_usd=True, external_vouchers=[]):
#         try:
#             # membership: 2 x one_year_credit and 2 x six_months_credit
#             memberships = self.break_memberships(membership)
#             # memberships: {'one_year_credit': 2, 'six_months_credit': 2}
#             packages = {}
#
#             for name in memberships:
#                 quantity = memberships[name]
#                 order_description, amount_per_package = self.get_base_amount_single(name,
#                                                                                     discount_code=discount_code,
#                                                                                     currency=currency)
#                 if price_reducing_code != '':
#                     discount_second = DiscountSecond(price_reducing_code)
#                     if discount_second.calculating_code:
#                         # Make sure discount applied on discount API before pass to the payment
#                         amount_per_package = discount_second.price(discount_code, currency, name)
#
#                 vouchers = []
#                 if voucher_dict is not None:
#                     vouchers = voucher_dict[name]
#
#                 packages[name] = {
#                     'quantity': quantity,
#                     'price': amount_per_package,
#                     'amount': amount_per_package * quantity,
#                     'currency': currency,
#                     'vouchers': vouchers,
#                 }
#
#                 if convert_to_usd:
#                     ratio, amount_per_package_usd = BasePaymentView().ratio_convert_to_usd(amount_per_package, currency)
#                     packages[name]['usd'] = amount_per_package_usd * quantity
#                     packages[name]['usd_ratio'] = ratio
#
#                 if currency == 'vnd' and len(memberships) == 1 and len(external_vouchers) > 0:
#                     """
#                     [{
#                         'provider': 'gotit',
#                         'total_amount': 0,
#                         'valid_vouchers_str': 'GOT_IT_VOUCHER1,GOT_IT_VOUCHER2'
#                     }]
#                     """
#                     format_external_vouchers = {}
#                     for val in external_vouchers:
#                         format_external_vouchers[val['provider']] = {
#                             "vouchers": val["valid_vouchers_str"],
#                             "amount": val["total_amount"],
#                         }
#                     packages[name]['external_vouchers'] = format_external_vouchers
#
#             if voucher_dict is not None:
#                 for name in voucher_dict:
#                     if name not in packages:
#                         packages[name] = {
#                             'quantity': 1,
#                             'price': 0,
#                             'amount': 0,
#                             'currency': currency,
#                             'vouchers': voucher_dict[name],
#                             'usd': 0,
#                             'usd_ratio': 1
#                         }
#
#             # packages: {'one_year_credit': {'quantity': 2, 'price': 39.2, 'amount': 78.4, 'description': '2 x one_year_credit'},
#             #            'six_months_credit': {'quantity': 2, 'price': 25.8, 'amount': 51.6, 'description': '2 x six_months_credit'}}
#         except Exception as e:
#             logger.exception("get_package_dict")
#             packages = None
#
#         return packages
#
#     def get_amount_second_discount(self, membership, discount_second: DiscountSecond, discount_code='', currency='', method=''):
#         discount_payoo_momo = 0
#         memberships, dict_package_price_data = self.get_amount_second_discount_multi(membership, discount_second, discount_code=discount_code, currency=currency, method=method)
#         order_description, amount_order = self.get_total_info(memberships, dict_package_price_data, discount_payoo_momo=discount_payoo_momo)
#
#         return order_description, amount_order
#
#     def get_total_info(self, memberships, dict_package_price_data, discount_payoo_momo=0):
#         order_description = ' + '.join(
#             [f'{memberships[name]} x {dict_package_price_data[name][0]}' for name in memberships if memberships[name]])
#
#         amount_order = sum([dict_package_price_data[name][1] for name in memberships]) + discount_payoo_momo
#
#         return order_description, amount_order
#
#     def get_amount_second_discount_multi(self, membership, discount_second: DiscountSecond, discount_code='', currency='', method=''):
#         memberships = self.break_memberships(membership)
#         result = {}
#         discount_first = DiscountFirst(discount_code, currency)
#         # discount_payoo_momo = 0
#         for name in memberships:
#             order_description = discount_first.get(name)['order_description']
#             amount_order = discount_second.price(discount_code, currency, name) * memberships[name]
#             result[name] = (order_description, amount_order)
#             # if name in ('one_year_credit', 'lifetime_membership') and method in ('payoo', 'momo') and currency == 'vnd':
#             #         discount_payoo_momo = -30000
#
#         return memberships, result
#
#
# class BasePaymentViewPP(MultiMembership, BasePaymentView):
#     """
#     For paypal multiple membership
#     """
#     currency = 'usd'
#
#     def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt,
#                          method='paypal', price_reducing_code='', lead_source='', discount_second=None):
#         voucher_list = {}
#         if not discount_second and price_reducing_code:
#             discount_second = DiscountSecond(price_reducing_code)
#         memberships = self.break_memberships(membership)
#         total_amt = 0
#         total_quantity = 0
#         for name in memberships:
#             _, usd_amount_order = self.get_base_amount_single(name, discount_code=discount_code, currency=self.currency)
#             if discount_second and discount_second.calculating_code:
#                 usd_amount_order = discount_second.price(discount_code, self.currency, name)
#             total_amt += usd_amount_order * memberships[name]
#             total_quantity += memberships[name]
#             voucher_list.update(BasePaymentView.gen_voucher_list(name, memberships[name],
#                                                                  discount_percent, discount_code,
#                                                                  usd_amount_order, method=method,
#                                                                  price_reducing_code=price_reducing_code,
#                                                                  discount_second=discount_second))
#             # print(name, voucher_list)
#         try:
#             if total_amt != float(amt):
#                 logger.warning(f'VN - generate voucher - amount of money: {amt} usd != {total_amt} usd'
#                                f'{discount_code} {price_reducing_code}')
#             if total_quantity > 1:
#                 logger.info(f'VN - generate multi voucher {total_quantity}')
#         except:
#             pass
#         return voucher_list
#
#
# class BasePaymentViewVN(MultiMembership, BasePaymentView):
#     """
#     For payoo and momo portal only
#     """
#     email_template_folder = 'emails/payment-new'
#     to_email = 'cs@elsanow.io'
#     method = 'payoo'
#     currency = 'vnd'
#
#     def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt,
#                          price_reducing_code='', method='momo/payoo', lead_source='', discount_second=None):
#         voucher_list = {}
#         code = None
#         if not discount_second and price_reducing_code:
#             discount_second = DiscountSecond(price_reducing_code)
#         memberships = self.break_memberships(membership)
#         total_amt = 0
#         total_quantity = 0
#         remaining_amt = amt
#         for name in memberships:
#             _, vn_amount_order = self.get_base_amount_single(name, discount_code=discount_code, currency=self.currency)
#             if discount_second and discount_second.calculating_code:
#                 vn_amount_order = discount_second.price(discount_code, self.currency, name)
#             usd_amount_order = self.convert_to_usd(vn_amount_order, 'vnd')
#             if method == 'cod':
#                 # IMPORTANT: COD price is dealing price, it is not the same with config price (usually smaller)
#                 # case 0: 1 package
#                 # case 2: multiple packages. TODO: allocate right amount money to each voucher
#                 usd_amount_order = min(remaining_amt, usd_amount_order)
#                 remaining_amt = max(0, remaining_amt - usd_amount_order)
#             total_amt += vn_amount_order * memberships[name]
#             total_quantity += memberships[name]
#             _discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vn_amount_order), name)
#             voucher_list.update(BasePaymentView.gen_voucher_list(name, memberships[name],
#                                                                  _discount_percent, discount_code,
#                                                                  usd_amount_order, method=method,
#                                                                  price_reducing_code=price_reducing_code,
#                                                                  discount_second=discount_second))
#         try:
#             if self.convert_to_usd(total_amt, 'vnd') > float(amt):
#                 logger.warning(f'VN - generate voucher - amount of money: {amt} usd < {total_amt} vnd'
#                                f'{discount_code} {price_reducing_code}')
#             if total_quantity > 1:
#                 logger.info(f'VN - generate multi voucher {total_quantity}')
#         except:
#             pass
#         return voucher_list
#
#
# # @log_cookie_all_view_function
# class BaseLead(BasePaymentView):
#     post_template = 'vn/pay_now_payment.html'
#     paypal_ID = '2PJCQ3AV6RLFA'
#     add_payoo_param = True
#     lead_source_default = ''
#     prefix_default = 'TELVI'
#     allow_discount = True
#     allow_paypal = True
#     not_allow_cod = False
#     allow_payoo_qr = True
#     tracking_lead = True
#     check_discount_url = '/payment/check-discount-multi'
#
#     def get_referrer(self, request):
#         url = request.META.get('HTTP_REFERER', '')
#         return url
#
#     def search_to_json(self, s):
#         try:
#             return dict(parse.parse_qsl(parse.urlsplit(s).query))
#         except:
#             return {}
#
#     def get_query_dict(self, request):
#         search = request.POST.get('search', self.get_referrer(request))
#         return self.search_to_json(search)
#
#     def get_first_discount_membership_info_dict(self, membership, discount_code='', currency=''):
#         return self.get_first_discount_single_membership_info_dict(membership, discount_code=discount_code, currency=currency)
#
#     def render(self, request, name, email, phone, membership, lead_source, discount_code, currency, crm_id,
#                crm_type='LEAD',
#                ):
#         web_tracking_lead_source = request.POST.get('web_tracking_lead_source', '')
#         # or f"{lead_source}_{discount_code}" ? -> save too much (for example VN pages we don't need to track)
#         if web_tracking_lead_source:
#             # For pages we want to track (Referrals/Affiliates)
#             self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                query_dict=self.get_query_dict(request),
#                                                cookie=request.COOKIES)
#         # else:
#         #     if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
#         #         web_tracking_lead_source = self.get_web_tracking_lead_source(crm_id)
#         discount_first = self.get_first_discount_membership_info_dict(membership, discount_code=discount_code, currency=currency)
#         order_description = discount_first['order_description']
#         amount_order = discount_first['discount_price']
#         return render(request, self.post_template,
#                       {
#                           'environ': settings.ENVIRON,
#                           'paypal_ID': self.paypal_ID,
#                           'check_discount_url': self.check_discount_url,
#                           'membership': membership,
#                           'order_description': order_description.replace(' and ', '</br>'),
#                           'name': name,
#                           'email': email,
#                           'type': crm_type,
#                           'phone': phone,
#                           'record_id': crm_id,
#                           'lead_source': lead_source,
#                           'web_tracking_lead_source': web_tracking_lead_source,
#                           'discount_code': discount_code,
#                           'is_mobile': self.is_mobile(request),
#                           'price': int(amount_order),
#                           **self.extra_params(request),
#                           'allow_discount': self.allow_discount,
#                           'allow_paypal': self.allow_paypal,
#                           'not_allow_cod': self.not_allow_cod,
#                           'allow_payoo_qr': self.allow_payoo_qr,
#                           'display_discount': self.display_discount(prefix=discount_code, currency=currency,
#                                                                     lead_source=lead_source),
#                           'tracking_lead': self.tracking_lead,
#                           'discount_first': discount_first,
#                           'vn_provinces': get_vn_provinces(),
#                           'configuration_global': configuration(),
#                           'time': get_time(),
#                           'currency': currency,
#                       })
#
#     # def handle_registration_form(self, request):
#     #     email = request.POST.get('email', '')
#     #     membership = request.POST.get('membership', 'lifetime_membership')
#     #     name = request.POST.get('name', '')
#     #     phone = request.POST.get('phone', '')
#     #     lead_source = request.POST.get('lead_source', self.lead_source_default)
#     #     facebook_adset = request.POST.get('facebook_adset', '')
#     #     discount_code = request.POST.get('discount_code', self.prefix_default)
#     #
#     #     gclid_field = request.POST.get('gclid_field', '')
#     #
#     #     utm_source = request.POST.get('source')
#     #     utm_campaign = request.POST.get('campaign', '')
#     #     utm_content = request.POST.get('content', '')
#     #     utm_term = request.POST.get('term', '')
#     #
#     #     currency = request.POST.get('currency', 'vnd')
#     #     # TODO: self.get_amount
#     #     order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code,
#     #                                                               currency=currency)
#     #     # -----------------------------
#     #     new_param = {
#     #         'campaign_id': request.POST.get('campaign_id'),
#     #         'adset_id': request.POST.get('adset_id'),
#     #         'ads_id': request.POST.get('ad_id'),
#     #         'Amount': amount_order,
#     #         'Package_Name': order_description.upper(),
#     #     }
#     #     email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
#     #                                                         email) else email
#     #     lead = self.check_phone_submit(phone, lead_source)
#     #     if lead:
#     #         crm_id = lead.CRMID
#     #         return HttpResponseRedirect(f'/payment/payment-lead/{crm_id}?prefix={discount_code}')
#     #     _ = self.validate_form(phone, name)
#     #     if not _['status']:
#     #         # TODO: come back with error message or create fake lead?
#     #         url = request.META.get('HTTP_REFERER', 'https://elsaspeak.com/payment/quantity-payment')
#     #         message = _["message"]
#     #         if '?' in url:
#     #             url = url + f'&error={message}'
#     #         else:
#     #             url = url + f'?error={message}'
#     #         return HttpResponseRedirect(url)
#     #     is_fake = False
#     #     try:
#     #         query_dict = self.get_query_dict(request)
#     #         post_data = request.POST.dict()
#     #         order_info = {
#     #             'Lead_source': lead_source,
#     #             'Discount_Code': discount_code,
#     #             'Amount': amount_order,
#     #             'Package': membership,
#     #             'Package_Name': order_description.upper(),
#     #             'Currency': currency.upper(),
#     #         }
#     #         crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
#     #                                       post_data=post_data, query_dict=query_dict, order_info=order_info,
#     #                                       cookie=request.COOKIE)
#     #     except:
#     #         logger.exception('Add new lead to crm fail')
#     #         # TODO: Cronjob to add lead?
#     #         crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#     #         is_fake = True
#     #         subject_email, from_email = f'CRM ID {crm_id} nonzoho', settings.EMAIL_HOST_USER
#     #         content_email = 'Create zoho lead fail. A fake lead record is saved to database. ' \
#     #                         'Contact developer to get infomation.'
#     #         to_emails = ('cs@elsanow.io', 'hung.vu@elasnow.io', 'tomia@elsanow.io')
#     #         pf.send_email_async(subject_email, content_email, from_email, to_emails)
#     #
#     #     # save lead to database
#     #     self.save_lead_db(is_fake, crm_id, name, phone, email, lead_source, membership,
#     #                       facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, **new_param)
#     #     return self.render(request, name, email, phone, membership, lead_source, discount_code, currency, crm_id,
#     #                        crm_type='LEAD')
#
#     def validate_membership(self, membership, **kwargs):
#         return membership in PACKAGES
#
#     def handle_registration_form_v2(self, request):
#         """
#         Improve function handle_registration_form:
#         - Create Fake LEAD ID
#         - Run create CRM LEAD in another thread to reduce response time and avoid CRM ERROR affect
#         - Required: FE need to call API to exchange Fake LEAD ID with Real CRM ID (via redis cache)
#         - Required: Clear cache action
#         - 27/05/2022: allow multiple packages & membership dict
#         """
#         # global EXCHANGE_CRM_MEM
#         _email = request.POST.get('email', '')
#         membership = request.POST.get('membership', '')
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
#             logging.warning(f'membership {membership} is not correct')
#             template = Template(f"Sorry, the membership code '{membership}' is not correct")
#             return HttpResponse(template.render(RequestContext(request)))
#
#         name = request.POST.get('name', '')
#         phone = request.POST.get('phone', '')
#         lead_source = request.POST.get('lead_source', self.lead_source_default)
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#         currency = request.POST.get('currency', 'vnd')
#         _email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
#                                                              _email) else _email
#         validating_result = self.validate_form(phone, name)
#         if not validating_result['status']:
#             url = self.invalid_data_redirect_url(request, membership, lead_source, discount_code, validating_result)
#             return HttpResponseRedirect(url)
#
#         request_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         while request_id in EXCHANGE_CRM_MEM:
#             request_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         # logger.info(f'Submit form: request_id {request_id} request {request.POST.dict()}')
#         self.crm_handler(request, name, _email, phone, membership, lead_source, discount_code, currency, request_id)
#         return self.render(request, name, _email, phone, membership, lead_source, discount_code, currency, request_id,
#                            crm_type='LEAD')
#
#     def invalid_data_redirect_url(self, request, membership, lead_source, discount_code, validating_result):
#         message = ','.join(validating_result["message"])
#         url = request.META.get('HTTP_REFERER', 'https://elsaspeak.com/payment/quantity-payment')
#         if not request.POST.dict():  # losing the data -> need resubmit (eg. when user refresh)
#             return url
#         '''
#         choosing between HTTP_REFERER and quantity-payment
#         if HTTP_REFERER: add alert to all landing page to show the input error -> not feasible
#         if quantity-payment: make sure to include lead source and keep other query params
#         '''
#         _ = url.split('?')
#         if len(_) > 1:
#             query_string = _[-1]
#         else:
#             query_string = ''
#
#         query_string = query_string.split('&error=')[0]
#         param_map = {
#             'lead_source': lead_source,
#             'discount_code': discount_code,
#             'member_quantity': '{' + f'"{membership}":"1"' + '}',
#             'is_extra_member': '1' if membership not in ['lifetime_membership', 'one_year_credit',
#                                                          'two_years_credit'] else ''
#         }
#         for key in param_map:
#             if query_string == '':
#                 query_string = f'{key}={param_map[key]}'
#             elif key not in query_string:
#                 query_string = f'{query_string}&{key}={param_map[key]}'
#         url = f'/payment/quantity-payment?{query_string}&error={message}'
#         return url
#
#     def crm_handler(self, request, name, _email, phone, membership, lead_source, discount_code, currency, request_id):
#         facebook_adset = request.POST.get('facebook_adset', '')
#         gclid_field = request.POST.get('gclid_field', '')
#         utm_source = request.POST.get('source')
#         utm_campaign = request.POST.get('campaign', '')
#         utm_content = request.POST.get('content', '')
#         utm_term = request.POST.get('term', '')
#         order_description, amount_order = self.get_first_discount_amount_and_description(membership,
#                                                                                          discount_code=discount_code,
#                                                                                          currency=currency)
#         # -----------------------------
#         new_param = {
#             'campaign_id': request.POST.get('campaign_id'),
#             'adset_id': request.POST.get('adset_id'),
#             'ads_id': request.POST.get('ad_id'),
#             'Amount': amount_order,
#             'Package_Name': order_description.upper(),
#             'Discount_Code_Selling_Price': discount_code,
#         }
#         _email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
#                                                              _email) else _email
#
#         query_dict = self.get_query_dict(request)
#         post_data = request.POST.dict()
#         order_info = {
#             'Lead_source': lead_source,
#             'Discount_Code': discount_code,
#             'Amount': amount_order,
#             'Package': membership,
#             'quantity_package': membership,
#             'amount_dict': MultiMembership().get_amount_dict(membership, discount_code=discount_code, currency=currency),
#             'Package_Name': order_description.upper(),
#             'Currency': currency.upper(),
#         }
#
#         cookie = request.COOKIES
#         cookie["user_agent"] = request.META.get("HTTP_USER_AGENT", "")
#         cookie["user_ip"] = request.META.get("REMOTE_ADDR", "")
#         self.save_lead(request_id, name, phone, _email, lead_source, membership,
#                        facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
#                        post_data=post_data, query_dict=query_dict, order_info=order_info, cookie=cookie, **new_param)
#
#     @pf.run_async_in_thread
#     def save_lead_db(self, is_fake, crm_id, name, phone, email, lead_source, membership,
#                      facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, **kwargs):
#         if is_fake:
#             lead_fake = self.create_lead_fake(crm_id, name, phone, email, lead_source, membership,
#                                               facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
#                                               gclid_field, 'NEW', **kwargs)
#         lead = self.create_lead_database(name, phone, email, lead_source, membership,
#                                          facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
#                                          **{'CRMID': crm_id, **kwargs})
#
#     @pf.logger_args
#     @pf.run_async_in_thread
#     def save_lead(self, request_id, name, phone, email, lead_source, membership,
#                   facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
#                   post_data={}, query_dict={}, order_info={}, cookie={}, **kwargs):
#         is_fake = True
#         crm_id = request_id
#         saving_lead_option = Affiliate.saving_lead_option(lead_source)
#         if saving_lead_option and saving_lead_option.get('send_lead_to_aff'):
#             Affiliate.saving_lead(lead_source, request_id, name, phone, email, membership, order_info, query_dict, cookie)
#         if not self.not_allow_cod or not saving_lead_option or saving_lead_option.get('send_lead_to_elsa_crm'):
#             try:
#                 lead = self.check_phone_submit(phone, lead_source)
#                 if lead:
#                     crm_id = lead.CRMID
#                     self.save_exchange_info(request_id, crm_id)
#                     return
#             except:
#                 pass
#             try:
#                 crm_id = self.create_lead_crm(name=name, phone=phone, email=email, lead_source=lead_source,
#                                               membership=membership, post_data=post_data, query_dict=query_dict,
#                                               order_info=order_info, cookie=cookie, **kwargs)
#                 is_fake = False
#             except Exception as e:
#                 logger.exception(f'Add new lead to crm fail cause {e} and request_id {request_id}')
#                 is_fake = True
#             self.save_exchange_info(request_id, crm_id, query_dict=query_dict, cookie=cookie)
#             # save lead to database
#         if is_fake:
#             lead_fake = self.create_lead_fake(crm_id, name, phone, email, lead_source, membership,
#                                               facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
#                                               gclid_field, 'NEW', **kwargs)
#             try:
#                 subject_email, from_email = f'CRM ID {crm_id} nonzoho', settings.EMAIL_HOST_USER
#                 content_email = 'Create zoho lead fail. A fake lead record is saved to database. ' \
#                                 'Contact developer to get infomation.'
#                 to_emails = ('cs@elsanow.io', 'hung.vu@elasnow.io', 'tomia@elsanow.io')
#                 pf.send_email_async(subject_email, content_email, from_email, to_emails)
#             except:
#                 pass
#         lead = self.create_lead_database(name, phone, email, lead_source, membership,
#                                          facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
#                                          **{'CRMID': crm_id, **kwargs})
#
#     def save_exchange_info(self, request_id, crm_id, query_dict={}, cookie={}):
#         # global EXCHANGE_CRM_MEM
#         EXCHANGE_CRM_MEM[request_id] = crm_id
#         web_tracking_lead_source = self.get_web_tracking_lead_source(request_id)
#         if web_tracking_lead_source:
#             self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                query_dict=query_dict,
#                                                cookie=cookie)
#
#     def extra_params(self, request):
#         return {}
#
#     def get_momo_pay_url(self, request):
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
#         order_description, amount = self.get_final_amount_and_description(membership, discount_code=discount_code, currency=currency)
#         try:
#             return payment_portal.generate_momo_url(record_id, membership, amount, order_description,
#                                                     discount_code, email, phone, name, _type, lead_source=lead_source,
#                                                     )
#         except Exception as e:
#             logger.error('Exception call momo url {}'.format(e))
#             return 'https://elsaspeak.com'
#
#
# # @log_cookie_all_view_function
# class BaseLeadView(MultiMembership, BaseLead):
#     get_api = 'momo_url'
#
#     def get(self, request):
#         if self.get_api == 'momo_url' and request.GET.get('record_id'):
#             pay_url = self.get_momo_pay_url(request)
#             return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')
#         else:
#             return HttpResponseRedirect('/')
#
#     def validate_membership(self, membership, membership_dict=None):
#         memberships = membership_dict if membership_dict else self.break_memberships(membership)
#         for key in memberships:
#             if key not in PACKAGES or type(memberships[key]) is not int:
#                 return False
#         return True
#
#     def post(self, request):
#         return self.handle_registration_form_v2(request)
#
#     def get_first_discount_membership_info_dict(self, membership, discount_code='', currency=''):
#         return self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)
#
#
# class ExchangeCrm(View):
#     def get(self, request):
#         request_id = request.GET.get('id')
#         n = 0
#         crm_id = EXCHANGE_CRM_MEM.get(request_id) or 'working'
#         while crm_id == 'working' and n < 10:
#             time.sleep(1)
#             crm_id = EXCHANGE_CRM_MEM.get(request_id) or 'working'
#             n += 1
#         if request_id in EXCHANGE_CRM_MEM:
#             del EXCHANGE_CRM_MEM[request_id]
#         return HttpResponse(crm_id, status=200)
