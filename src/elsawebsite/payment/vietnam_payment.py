import base64
import datetime
import hashlib
import hmac
import json
import logging
import re
import urllib
import uuid
from urllib import parse
from urllib.parse import urlparse
import requests
import jwt
import xmltodict
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import get_template

from api.models import SuccessPayment, OrderVAT, PaymentFailCases
from api.models_campaign import CampaignK12Registration, CampaignK12EntryIDs
from api.models_yola import YolaActivationCode
from combo.models import Combo, BasicProductType
from configuration.data import configuration
from configuration.models import AdminIp
from discount.models import DiscountCode, GotitDiscountCode, SodexotDiscountCode
from elsawebsite import utils
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst, BUY1GET1, PACKAGES, ORDER_DESCRIPTION
from elsawebsite.payment.base import BaseVoucherPayment
from elsawebsite.utils.dsm_client import send_data_to_dsm_server
from elsawebsite.utils.gotit_api import gotit_mark_used_voucher
from elsawebsite.utils.payment_portal import ShopeeTweak, generate_redirect_shopee_signature, \
    generate_shopee_signature_check, covert_time_delta, PaypalVietnamTweak, My2C2PVietnamTweak, VNPayTweak, \
    My2C2PIndoTweak, PaypalTaiwanTweak, PaypalIndoTweak, PaypalSeaTweak, PaypalHongkongTweak, \
    PaypalBrazilTweak, PaypalJapanTweak, AfteeTaiwanTweak, PagSeguroTweak, PaypalUSTweak, encrypt_order_email_md5
from elsawebsite.utils.sodexo_api import sodexo_mark_used_vouchers
from elsawebsite.utils.vnpay import VNPAY
from elsawebsite.utils.voucher_util import OXFORD_BOOKS, product_code_to_product_type
from helper import profile as pf
from elsawebsite.utils import fpt, gsheet, discount
from elsawebsite.utils import email as email_sender
from elsawebsite.utils import get_ip, get_device, voucher_util
from elsawebsite.utils import payment_portal
from elsawebsite.utils import zoho
from elsawebsite.utils.payment_check import check_payoo_order
from elsawebsite.utils.currency_format import currency_mapping
from elsawebsite.payment.paypal_payment import NewPayPal

logger = logging.getLogger(__name__)


class MultiMembership(BaseVoucherPayment):
    """
    History
    - First version:
    + support string format: 2 x lifetime_membership and 3 x one_year_credit ...
    + Break string membership to dict format: {'lifetime_membership' : 2, 'one_year_credit': 3}
    - TODO: Support dict membership input
    """

    def get_base_amount_single(self, membership, *args, **kwargs):
        return self.get_first_discount_amount_and_description(membership, *args, **kwargs)

    @staticmethod
    def break_memberships(membership):
        _memberships = membership.split(' and ')
        memberships = {}
        for _ in _memberships:
            info = _.split(' x ')
            number, name = info if len(info) > 1 else (1, info[0])
            number = number if str(number).isdigit() else "1"
            memberships[name] = int(number)
        return memberships

    @staticmethod
    def join_memberships(memberships):
        return ' and '.join(
            [f'{memberships[name]} x {name}' for name in memberships if memberships[name]])

    def get_discount_percent(self, discount_code, currency, amt, membership):
        _ = self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)
        try:
            base_price = _['base_price']
            return 100 - round(amt * 100 / base_price)
        except:
            return _['discount_percent']

    def get_first_discount_multiple_membership_info_dict(self, membership, discount_code='', currency=''):
        memberships = self.break_memberships(membership)
        discount_first = DiscountFirst(discount_code, currency)
        result = {}
        list_packages = []
        order_description = ''
        order_description_short = ''
        membership_discount_first = {}
        for name in memberships:
            membership_discount_first = discount_first.get(name)
            result[name] = membership_discount_first
        quantity = sum(memberships.values())
        if quantity > 1:
            order_description = ' and '.join(
                [f'{memberships[name]} x {result[name]["order_description"]}' for name in memberships if memberships[name]])
            order_description_short = ' and '.join(
                [f'{memberships[name]} x {result[name]["order_description_short"]}' for name in memberships if memberships[name]])
            for name in memberships:
                order_info = {
                    "package_name": f'{memberships[name]} {result[name]["order_description"]}',
                    "package_name_short": f'{memberships[name]} {result[name]["order_description_short"]}',
                    "discount_price": result[name]["discount_price"],
                }
                list_packages.append(order_info)
        else:
            for name in memberships:
                order_description = result[name]["order_description"]
                order_description_short = result[name]["order_description_short"]
                list_packages.append({
                    "package_name": result[name]["order_description"],
                    "package_name_short": result[name]["order_description_short"],
                    "discount_price": result[name]["discount_price"],
                })
        discount_payoo_momo = 0
        discount_price = sum([result[name]["discount_price"] * memberships[name] for name in memberships]) + discount_payoo_momo
        base_price = sum([result[name]["base_price"] * memberships[name] for name in memberships])
        usd = sum([result[name]["usd"] * memberships[name] for name in memberships])
        base_usd = sum([result[name]["base_usd"] * memberships[name] for name in memberships])
        discount_percent = 100 - round(discount_price * 100 / base_price) if base_price > 0 else 0
        return {
            'currency': membership_discount_first['currency'],  # or discount_first.currency
            'membership': membership,
            'order_description': order_description,
            'list_packages': list_packages,
            'base_price': base_price,
            'discount_percent': discount_percent,
            'discount_price': discount_price,
            'order_description_short': order_description_short,
            'usd': usd,
            'base_usd': base_usd,
        }

    def get_first_discount_amount_and_description(self, membership, discount_code='', currency=''):
        _ = self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)
        if currency == 'usd':
            return _['order_description'], _['usd']
        return _['order_description'], _['discount_price']

    def get_first_discount_amount_and_description_and_currency(self, membership, discount_code='', currency=''):
        _ = self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)
        if currency == 'usd':
            return _['order_description'], _['usd'], 'usd'
        return _['order_description'], _['discount_price'], _['currency']

    def get_amount_dict(self, membership, discount_code, currency):
        memberships = self.break_memberships(membership)
        amount_dict = {}

        for name in memberships:
            order_description, amount_per_package = self.get_base_amount_single(name,
                                                                                discount_code=discount_code,
                                                                                currency=currency)
            amount_dict[name] = amount_per_package * memberships[name]

        return amount_dict

    def get_amount_multi(self, membership, discount_code, currency):
        memberships = self.break_memberships(membership)
        amount_dict = {}
        discount_first = DiscountFirst(discount_code, currency)
        for name in memberships:
            order_description = discount_first.get(name)['order_description']
            if currency == 'usd' and discount_first.get(name)['usd']:
                amount_per_package = discount_first.get(name)['usd']
            else:
                amount_per_package = discount_first.get(name)['discount_price']
            # order_description, amount_per_package = self.get_base_amount_single(name,
            #                                                                     discount_code=discount_code,
            #                                                                     currency=currency)
            amount_dict[name] = (order_description, amount_per_package * memberships[name])

        return memberships, amount_dict

    def get_package_dict(self, membership, discount_code, currency, price_reducing_code='', voucher_dict=None, convert_to_usd=True, external_vouchers=()):
        try:
            # membership: 2 x one_year_credit and 2 x six_months_credit
            memberships = self.break_memberships(membership)
            # memberships: {'one_year_credit': 2, 'six_months_credit': 2}
            packages = {}
            added_external_voucher = False
            for name in memberships:
                quantity = memberships[name]
                order_description, amount_per_package = self.get_base_amount_single(name,
                                                                                    discount_code=discount_code,
                                                                                    currency=currency)
                if price_reducing_code != '':
                    discount_second = DiscountSecond(price_reducing_code)
                    if discount_second.calculating_code:
                        # Make sure discount applied on discount API before pass to the payment
                        amount_per_package = discount_second.price(discount_code, currency, name)

                vouchers = []
                if voucher_dict is not None:
                    vouchers = voucher_dict[name]

                packages[name] = {
                    'quantity': quantity,
                    'price': amount_per_package,
                    'amount': amount_per_package * quantity,
                    'currency': currency,
                    'vouchers': vouchers,
                    'product_type': product_code_to_product_type(name, None)
                }

                if convert_to_usd:
                    ratio, amount_per_package_usd = self.ratio_convert_to_usd(amount_per_package, currency)
                    packages[name]['usd'] = amount_per_package_usd * quantity
                    packages[name]['usd_ratio'] = ratio

                if currency == 'vnd' and not added_external_voucher and len(external_vouchers) > 0:
                    """
                    [{
                        'provider': 'gotit',
                        'total_amount': 0,
                        'valid_vouchers_str': 'GOT_IT_VOUCHER1,GOT_IT_VOUCHER2'
                    }]
                    """
                    format_external_vouchers = {}
                    for val in external_vouchers:
                        format_external_vouchers[val['provider']] = {
                            "vouchers": val["valid_vouchers_str"],
                            "amount": val["total_amount"],
                        }
                    packages[name]['external_vouchers'] = format_external_vouchers
                    added_external_voucher = True

            if voucher_dict is not None:
                for name in voucher_dict:
                    if name not in packages:
                        packages[name] = {
                            'quantity': 1,
                            'price': 0,
                            'amount': 0,
                            'currency': currency,
                            'vouchers': voucher_dict[name],
                            'usd': 0,
                            'usd_ratio': 1,
                            'product_type': product_code_to_product_type(name, None)
                        }

            # packages: {'one_year_credit': {'quantity': 2, 'price': 39.2, 'amount': 78.4, 'description': '2 x one_year_credit'},
            #            'six_months_credit': {'quantity': 2, 'price': 25.8, 'amount': 51.6, 'description': '2 x six_months_credit'}}
        except Exception as e:
            logger.exception("get_package_dict")
            packages = None

        return packages

    def get_amount_second_discount(self, membership, discount_second: DiscountSecond, discount_code='', currency='', method=''):
        discount_payoo_momo = 0
        memberships, dict_package_price_data = self.get_amount_second_discount_multi(membership, discount_second, discount_code=discount_code, currency=currency, method=method)
        order_description, amount_order = self.get_total_info(memberships, dict_package_price_data, discount_payoo_momo=discount_payoo_momo)

        return order_description, amount_order

    def get_total_info(self, memberships, dict_package_price_data, discount_payoo_momo=0):
        """
        :param memberships: {
            membership: quantity,
            ...
        }
        :param dict_package_price_data: {
            membership: (order_description, amount_order),
            ...
        }
        """
        order_description = ' + '.join(
            [f'{memberships[name]} x {dict_package_price_data[name][0]}' for name in memberships if memberships[name]])

        amount_order = sum([dict_package_price_data[name][1] for name in memberships]) + discount_payoo_momo

        return order_description, amount_order

    def get_amount_second_discount_multi(self, membership, discount_second: DiscountSecond, discount_code='', currency='', method=''):
        memberships = self.break_memberships(membership)
        result = {}
        discount_first = DiscountFirst(discount_code, currency)
        # discount_payoo_momo = 0
        for name in memberships:
            order_description = discount_first.get(name)['order_description']
            amount_order = discount_second.price(discount_code, currency, name) * memberships[name]
            result[name] = (order_description, amount_order)
            # if name in ('one_year_credit', 'lifetime_membership') and method in ('payoo', 'momo') and currency == 'vnd':
            #         discount_payoo_momo = -30000

        return memberships, result

    def get_amount_second_discount_multi_obj(self, memberships, discount_second: DiscountSecond, discount_code='', currency=''):
        result = {}
        discount_first = DiscountFirst(discount_code, currency)
        # discount_payoo_momo = 0
        for item in memberships.split(','):
            name = item.strip()
            amount_order = discount_second.price(discount_code, currency, name)
            result[name] = amount_order

        return result


def membership_validator(view, req):
    def _membership_validate():
        if req.method == 'GET':
            if req.GET.get('combo'):
                return True
            membership = req.GET.get('membership')
            if membership is not None:
                memberships = MultiMembership.break_memberships(membership)
                for key in memberships:
                    if key not in PACKAGES:
                        logger.warning(f'400 wrong membership! {membership}')
                        return False
                return True
        elif req.method == 'POST':
            if req.POST.get('combo'):
                return True
            membership = req.POST.get('membership')
            memberships = MultiMembership.break_memberships(membership)
            if membership is not None:
                for key in memberships:
                    if key not in PACKAGES:
                        logger.warning(f'400 wrong membership! {membership}')
                        return False
                return True
        return False

    if not _membership_validate():
        return HttpResponse('wrong membership!', status=400)


validate_membership_decorator = pf.create_validation_decorator_for_class(membership_validator,
                                                                         HttpResponse('Invalidated', status=400))


class BasePaymentViewVN(BaseVoucherPayment):
    email_template_folder = 'emails/payment-new'
    to_email = 'cs@elsanow.io'
    method = 'payoo'
    currency = 'vnd'
    multiple_support = False
    payment_error_timeout_msg = "Xin lỗi, Hệ thống mất quá nhiều thời gian để xử lý, vui lòng liên hệ bộ phận chăm sóc khách hàng để được hỗ trợ!"

    def validate_membership(self, membership, **kwargs):
        return membership in PACKAGES

    @staticmethod
    def bonus(price_reducing_code, membership=''):
        """For email template"""
        return discount.bonus(price_reducing_code, membership)

    @staticmethod
    def _gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, method='', price_reducing_code='',
                          discount_second=None, lead_source='', site_code='',
                          mode_multiple_onetime=False, multiple_onetime_type=''):

        prefix = discount_code
        if method == settings.STRIPE_METHOD:
            voucher_dict = {}
        else:
            voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, prefix, amt, site_code=site_code,
                                                         mode_multiple_onetime=mode_multiple_onetime, multiple_onetime_type=multiple_onetime_type)
        buy1get1 = BUY1GET1.check_buy1get1(discount_code, membership, quantity, method=method)
        # prefix = gsheet.modify_prefix(prefix, method=method)
        for item in buy1get1:
            if item['membership'] not in voucher_dict:
                voucher_dict.update(voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0))
            else:
                _voucher_dict = voucher_util.gen_voucher_list(item['membership'], item['quantity'], 100, prefix, 0)
                voucher_dict[item['membership']].extend(
                    _voucher_dict[item['membership']]
                )

        if not discount_second and price_reducing_code:
            discount_second = DiscountSecond(price_reducing_code)
        if discount_second and discount_second.available:
            _membership_bogo = getattr(discount_second.calculating_code,
                                       membership.replace('credit', 'bogo').replace('membership', 'bogo'), '')
            if _membership_bogo:
                logger.info(f'Apply buy {membership} get {_membership_bogo} for DiscountSecond {price_reducing_code}')
                memberships_bogo = [x.strip() for x in _membership_bogo.split(',')]
                for membership_bogo in memberships_bogo:
                    if membership_bogo in PACKAGES:
                        if membership_bogo not in voucher_dict:
                            voucher_dict.update(voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0))
                        else:
                            _voucher_dict = voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0)
                            voucher_dict[membership_bogo].extend(_voucher_dict[membership_bogo])
                    else:
                        re_check = re.match('^(TELVIOXFORD)|(BDOXFORD)', membership_bogo)
                        if re_check:
                            _num = re_check.end()
                            _OXFORD_MEMBERSHIP_TYPE = 'lifetime_membership'
                            _OXFORD_VOUCHER_KEY = 'Oxford'
                            if len(membership_bogo) > _num and membership_bogo[_num] in OXFORD_BOOKS:
                                _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]
                            elif len(membership_bogo) > _num + 2 and membership_bogo[_num:_num + 3] in OXFORD_BOOKS:
                                _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]

                            _voucher_dict = voucher_util.gen_voucher_list(_OXFORD_MEMBERSHIP_TYPE, 1, 100,
                                                                          membership_bogo, 0)
                            if _OXFORD_VOUCHER_KEY not in voucher_dict:
                                voucher_dict[_OXFORD_VOUCHER_KEY] = _voucher_dict[_OXFORD_MEMBERSHIP_TYPE]
                            else:
                                voucher_dict[_OXFORD_VOUCHER_KEY].extend(_voucher_dict[_OXFORD_MEMBERSHIP_TYPE])

        return voucher_dict

    @staticmethod
    def gen_voucher_bogo_for_second_discount(membership, quantity, discount_percent, discount_code, amt, method='',
                                             price_reducing_code='',
                                             discount_second=None, lead_source=''):
        prefix = discount_code
        voucher_dict = {}
        if not discount_second and price_reducing_code:
            discount_second = DiscountSecond(price_reducing_code)
        if discount_second and discount_second.available:
            _membership_bogo = getattr(discount_second.calculating_code,
                                       membership.replace('credit', 'bogo').replace('membership', 'bogo'), '')
            if _membership_bogo:
                logger.info(f'Apply buy {membership} get {_membership_bogo} for DiscountSecond {price_reducing_code}')
                memberships_bogo = [x.strip() for x in _membership_bogo.split(',')]
                for membership_bogo in memberships_bogo:
                    if membership_bogo in PACKAGES:
                        if membership_bogo not in voucher_dict:
                            voucher_dict.update(voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0))
                        else:
                            _voucher_dict = voucher_util.gen_voucher_list(membership_bogo, 1, 100, prefix, 0)
                            voucher_dict[membership_bogo].extend(_voucher_dict[membership_bogo])
                    else:
                        re_check = re.match('^(TELVIOXFORD)|(BDOXFORD)', membership_bogo)
                        if re_check:
                            _num = re_check.end()
                            _OXFORD_MEMBERSHIP_TYPE = 'lifetime_membership'
                            _OXFORD_VOUCHER_KEY = 'Oxford'
                            if len(membership_bogo) > _num and membership_bogo[_num] in OXFORD_BOOKS:
                                _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]
                            elif len(membership_bogo) > _num + 2 and membership_bogo[_num:_num + 3] in OXFORD_BOOKS:
                                _OXFORD_VOUCHER_KEY = OXFORD_BOOKS[membership_bogo[_num]]

                            _voucher_dict = voucher_util.gen_voucher_list(_OXFORD_MEMBERSHIP_TYPE, 1, 100,
                                                                          membership_bogo, 0)
                            if _OXFORD_VOUCHER_KEY not in voucher_dict:
                                voucher_dict[_OXFORD_VOUCHER_KEY] = _voucher_dict[_OXFORD_MEMBERSHIP_TYPE]
                            else:
                                voucher_dict[_OXFORD_VOUCHER_KEY].extend(_voucher_dict[_OXFORD_MEMBERSHIP_TYPE])
        return voucher_dict

    def merge_2_voucher_dict(self, dict_1, dict_2):
        for membership in dict_2:
            if membership not in dict_1:
                dict_1.update({membership: dict_2[membership]})
            else:
                dict_1[membership].extend(dict_2[membership])

    def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt, method='', price_reducing_code='',
                         discount_second=None, lead_source='', site_code='',
                         mode_multiple_onetime=False, multiple_onetime_type='', **kwargs):
        return self._gen_voucher_list(membership, quantity, discount_percent, discount_code, amt,
                                      method=method, price_reducing_code=price_reducing_code,
                                      discount_second=discount_second, lead_source=lead_source, site_code=site_code,
                                      mode_multiple_onetime=mode_multiple_onetime, multiple_onetime_type=multiple_onetime_type)

    @pf.run_async_in_thread
    def handle_mark_used_gotit_voucher(self, voucher, bill_number, total_bill):
        try:
            GotitDiscountCode.mark_used(code=voucher)
        except Exception as e:
            logger.exception(f"Got It discount code mark used {voucher}")
        gotit_mark_used_voucher(voucher=voucher, bill_number=bill_number, total_bill=total_bill)

    @pf.run_async_in_thread
    def handle_mark_used_sodexo_vouchers(self, vouchers_str, bill_number):
        vouchers = vouchers_str.split(',')
        try:
            for voucher in vouchers:
                SodexotDiscountCode.mark_used(code=voucher)
        except Exception as e:
            logger.exception(f"Sodexo discount code mark used {vouchers_str}")
        sodexo_mark_used_vouchers(vouchers, bill_number)

    def mark_used_external_voucher(self, external_vouchers, order_no, amount):
        """
        [
            {
                "provider": "gotit",
                "vouchers":
                [
                    {
                        "valid": true,
                        "amount": 20000,
                        "voucher": "2500324065",
                        "currency": "vnd"
                    }
                ],
                "total_amount": 20000,
                "valid_vouchers_str": "2500324065"
            }
        ]
        """
        for val in external_vouchers:
            if val['provider'] == 'gotit' and len(val['vouchers']) > 0:
                for voucher in val['vouchers']:
                    if voucher['valid']:
                        self.handle_mark_used_gotit_voucher(voucher=voucher['voucher'],
                                                            bill_number=order_no,
                                                            total_bill=amount)
            elif val['provider'] == 'sodexo' and len(val['vouchers']) > 0:
                self.handle_mark_used_sodexo_vouchers(vouchers_str=val['valid_vouchers_str'],
                                                      bill_number=order_no)

    def retrieve_external_code(self, discount_code, lead_source, membership, order_no):
        if discount_code in settings.YOLA_DISCOUNT_CODES:
            code_type = settings.YOLA_DISCOUNT_CODES[discount_code].get('code_type')
            if not code_type:
                logger.warning(f'Can not get Yola voucher code_type: {discount_code}, order_no: {order_no},'
                               f'lead_source: {lead_source}, membership: {membership}')
            yola_obj = YolaActivationCode.get_next_one(referent_id=order_no, code_type=code_type)
            if not yola_obj:
                logger.warning(f'Can not get Yola voucher discount_code: {discount_code}, order_no: {order_no},'
                               f'lead_source: {lead_source}, membership: {membership}')
            self.external_codes = {
                settings.YOLA_KEY_NAME: [yola_obj.code] if yola_obj else []
            }

    def get_template_vn(self, discount_code):
        page_template = 'pages/payment/new-vn.html'
        if discount_code in settings.YOLA_DISCOUNT_CODES:
            page_template = settings.YOLA_TEMPLATE
        return page_template

    def get_email_template(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        is_upgrade = kwargs.get('is_upgrade', False)
        if discount_code in settings.YOLA_DISCOUNT_CODES:
            plaintext_file = f'{self.email_template_folder}/voucher-vn.txt'
            htmly_file = 'emails/elsa-yola-combo-email/index.html'
        elif country == 'TH' or discount_code in ('THTEL', 'THEXT6M', 'THEXT1Y', 'THREMKT'):
            plaintext_file = f'{self.email_template_folder}/voucher-th.txt'
            htmly_file = f'{self.email_template_folder}/voucher-th.html'
            if is_upgrade:
                plaintext_file = f'{self.email_template_folder}/voucher-upgrade-th.txt'
                htmly_file = f'{self.email_template_folder}/voucher-upgrade-th.html'
        elif country == 'ID' or discount_code in ('IDTEL'):
            plaintext_file = f'{self.email_template_folder}/voucher-en.txt'
            htmly_file = f'{self.email_template_folder}/voucher-id.html'
            if is_upgrade:
                plaintext_file = f'{self.email_template_folder}/voucher-upgrade-id.txt'
                htmly_file = f'{self.email_template_folder}/voucher-upgrade-id.html'
        elif country == 'TW' or country == 'HK':
            plaintext_file = f'{self.email_template_folder}/voucher-en.txt'
            htmly_file = f'{self.email_template_folder}/voucher-tw.html'
            if is_upgrade:
                plaintext_file = f'{self.email_template_folder}/voucher-upgrade-tw.txt'
                htmly_file = f'{self.email_template_folder}/voucher-upgrade-tw.html'
        elif country == 'BR':
            plaintext_file = f'{self.email_template_folder}/voucher-br.txt'
            htmly_file = f'{self.email_template_folder}/voucher-br.html'
        elif country == 'JP':
            plaintext_file = f'{self.email_template_folder}/voucher-jp.txt'
            htmly_file = f'{self.email_template_folder}/voucher-jp.html'
        elif country == 'PH' or country == 'SG' or country == 'MY' or country == 'LA' or country == 'All' or country == 'MX' or country == 'US':
            plaintext_file = f'{self.email_template_folder}/voucher-en.txt'
            htmly_file = f'{self.email_template_folder}/voucher-sea.html'
        else:
            mode_multiple_onetime = kwargs.get('mode_multiple_onetime', False)
            multiple_onetime_type = kwargs.get('multiple_onetime_type', '')
            if mode_multiple_onetime and multiple_onetime_type == 'group':
                plaintext_file = f'{self.email_template_folder}/voucher-family-vn.txt'
                htmly_file = f'{self.email_template_folder}/voucher-family-vn.html'
            elif is_upgrade:
                plaintext_file = f'{self.email_template_folder}/voucher-upgrade-vn.txt'
                htmly_file = f'{self.email_template_folder}/voucher-upgrade-vn.html'
            else:
                plaintext_file = f'{self.email_template_folder}/voucher-vn.txt'
                htmly_file = f'{self.email_template_folder}/voucher-vn.html'
                membership = kwargs.get("membership", "")
                if "lifetime_membership_ai_role_play_sa" in membership:
                    plaintext_file = f'{self.email_template_folder}/cb-notify-vn.txt'
                    htmly_file = f'{self.email_template_folder}/cb-notify-vn.html'

        return plaintext_file, htmly_file

    def get_template(self, country, discount_code='', method=None):
        if discount_code in ('THTEL', 'THEXT6M', 'THEXT1Y', 'THREMKT'):
            page_template = 'pages/payment/new-th.html'
        elif country == 'TH':
            page_template = 'pages/payment/new-th.html'
        elif country == 'LA' or country == 'PH' or country == 'MY' or country == 'SG' or country == 'MX' or country == 'US':
            page_template = 'pages/payment/thank-you-sea.html'
        elif country == 'GLOBAL':
            page_template = 'pages/payment/thank-you-global.html'
        elif country == 'TW' or country == 'HK':
            page_template = 'pages/payment/new-tw.html'
        elif country == 'BR':
            page_template = 'pages/payment/new-br.html'
        elif country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        elif method == settings.MY2C2P_INDO_METHOD or country == 'ID' or discount_code in ('IDTEL'):
            page_template = 'pages/payment/new-id.html'
        else:
            page_template = 'pages/payment/new-vn.html'
        return page_template

    def post_to_gsheet(self, *args, **kwargs):
        self.post_to_rev_tracking_vietnam(*args, **kwargs)
        self.post_to_gsheet_vietnam(*args, **kwargs)

    def success_payment(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                        lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
                        method, payment_info, check_voucher_created=True):
        voucher_created = False
        if check_voucher_created:
            try:
                voucher_created = voucher_util.check_voucher_created(order_no)
            except Exception as e:
                logger.exception("check_voucher_created {}".format(order_no))

        if not voucher_created:
            ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
            currency_check = currency_mapping(currency).lower()
            if currency_check == 'vnd':
                vnd_amount = amount
            elif currency_check == 'thb':
                try:
                    _ratio = configuration().get('THBVND') or settings.CRM_THB_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert thb to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'idr':
                try:
                    _ratio = configuration().get('IDRVND') or settings.CRM_IDR_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert idr to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'twd':
                try:
                    _ratio = configuration().get('TWDVND') or settings.CRM_TWD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert twd to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'hkd':
                try:
                    _ratio = configuration().get('HKDVND') or settings.CRM_HKD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert hkd to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'jpy':
                try:
                    _ratio = configuration().get('JPYVND') or settings.CRM_JPY_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert jpy to vnd')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'sgd':
                try:
                    _ratio = configuration().get('SGDVND') or settings.CRM_SGD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert sgd to vnd')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            else:
                vnd_amount = self.convert_usd_to_vnd(usd_amount)

            external_vouchers = []
            if currency.lower() == 'vnd' and vnd_amount:
                external_vouchers = payment_info.get('data_order', {}).get('check_external_vouchers', [])

            if len(external_vouchers) > 0:
                self.mark_used_external_voucher(external_vouchers=external_vouchers, order_no=order_no,
                                                amount=vnd_amount)
                total_external_amount = sum([val['total_amount'] for val in external_vouchers])
                # get amount before discount
                before_external_voucher_vnd_amount = int(vnd_amount) + int(total_external_amount)
                before_external_voucher_ratio, before_external_voucher_usd_amount = self.ratio_convert_to_usd(
                    before_external_voucher_vnd_amount, currency)
                before_external_voucher_amount = before_external_voucher_vnd_amount
            else:
                before_external_voucher_usd_amount = usd_amount
                before_external_voucher_vnd_amount = vnd_amount
                before_external_voucher_amount = amount

            discount_percent = self.get_discount_percent(discount_code, currency, before_external_voucher_amount,
                                                         membership)
            if not discount_code:
                discount_code = 'VNTEL'
            if price_reducing_code:
                DiscountCode.count_apply(price_reducing_code)
            discount_second = DiscountSecond(price_reducing_code)
            discount_second.mark_unique_code_used(membership=membership, method=method,
                                                  price=amount, prefix=discount_code, lead_source=lead_source)
            lang = 'vi' if customer_country == 'VN' else 'en'
            data_order = payment_info.get('data_order', {}) or {}
            mode_multiple_onetime = data_order.get('mode_multiple_onetime', False)
            multiple_onetime_type = data_order.get('multiple_onetime_type', '') or ''
            self.voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                                              before_external_voucher_usd_amount,
                                                              mode_multiple_onetime=mode_multiple_onetime,
                                                              multiple_onetime_type=multiple_onetime_type)
            voucher_list = self.list_from_dict(self.voucher_dict, add_membership_info=True, lang=lang)
            # BOGO set on discount code
            self.voucher_dict_bogo = self.gen_voucher_bogo(membership, quantity, discount_code, method=self._method)
            voucher_list_bogo = self.list_from_dict(self.voucher_dict_bogo, add_membership_info=True, lang=lang)

            # BOGO set on price_reducing_code
            voucher_dict_bogo_2nd = self.gen_voucher_bogo_for_second_discount(membership, quantity, discount_percent,
                                                                              discount_code,
                                                                              before_external_voucher_usd_amount,
                                                                              price_reducing_code=price_reducing_code,
                                                                              method=method.lower(), lead_source='',
                                                                              discount_second=discount_second)
            voucher_list_bogo_2nd = self.list_from_dict(voucher_dict_bogo_2nd, add_membership_info=True, lang=lang)
            self.merge_2_voucher_dict(self.voucher_dict_bogo, voucher_dict_bogo_2nd)  # go into the first dict

            package_dict = {
                membership: {
                    'quantity': quantity,
                    'amount': before_external_voucher_vnd_amount,
                    'currency': currency,
                    'vouchers': voucher_list,
                    'usd': before_external_voucher_usd_amount,
                    'usd_ratio': ratio,
                    'product_type': product_code_to_product_type(membership, None)
                }
            }
            for name in self.voucher_dict_bogo:
                if name not in package_dict:
                    package_dict[name] = {
                        'quantity': 1,
                        'price': 0,
                        'amount': 0,
                        'currency': currency,
                        'vouchers': self.voucher_dict_bogo[name],
                        'usd': 0,
                        'usd_ratio': 1,
                        'product_type': product_code_to_product_type(name, None)
                    }
                else:
                    package_dict[name]['vouchers'] += self.voucher_dict_bogo[name]

            self.voucher_list = voucher_list + voucher_list_bogo + voucher_list_bogo_2nd
            self.merge_2_voucher_dict(self.voucher_dict, self.voucher_dict_bogo)
            self.retrieve_external_code(discount_code, lead_source, membership, order_no)
            for name in self.external_codes:
                package_dict[name] = {
                    'quantity': 1,
                    'price': 0,
                    'amount': 0,
                    'currency': currency,
                    'vouchers': self.external_codes[name],
                    'usd': 0,
                    'usd_ratio': 1,
                    'product_type': 'EXTERNAL_CODES'
                }

            dynamo_voucher_list = []
            voucher_list_and_external_code = []
            for v in self.voucher_list:
                dynamo_voucher_list.append(v)
                voucher_list_and_external_code.append(v)
            for _membership, _list in self.external_codes.items():
                dynamo_voucher_list += [f'{code}|||{_membership}' for code in _list]
                voucher_list_and_external_code += [f'{code} ({_membership.replace("_", "")})' for code in _list]
            # for _membership, _list in self.external_codes.items():
            #     self.voucher_list += [f'{code}|||{_membership}' for code in _list]

            voucher_util.post_to_dynamodb(order_no, discount_percent,dynamo_voucher_list, customer_email, discount_code,
                                          membership, package_dict=package_dict)

            if discount_code == 'SUBSCRIPT':
                self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
            else:
                self.send_email(customer_name, customer_email, self.voucher_list,
                                discount_code, customer_country,
                                **self.bonus(price_reducing_code, membership=membership),
                                **self.external_codes,
                                membership=membership,
                                package_name=ORDER_DESCRIPTION.get('vi', {}).get(membership, membership),
                                product_types=self.get_product_types(package_dict),
                                mode_multiple_onetime=mode_multiple_onetime,
                                multiple_onetime_type=multiple_onetime_type,
                                family_member_count=voucher_util.get_group_slot(membership))
                if phone and customer_country == 'VN':
                    for _membership, _voucher_list in self.voucher_dict.items():
                        fpt.send_to_fpt(customer_name, customer_email, _voucher_list,
                                        phone, str(_membership), method)
                    for _membership, _voucher_list in self.external_codes.items():
                        if _membership == settings.YOLA_KEY_NAME:
                            try:
                                format_phone = utils.SMS.format_vn_phone(phone)
                                if format_phone:
                                    utils.SMS.send_sms(format_phone,
                                                    f"ELSA kinh gui ma kich hoat YOLA: {','.join(_voucher_list)}")
                            except:
                                pass

            now = datetime.datetime.now()
            formatted_date = now.strftime("%Y-%m-%d")
            month = now.strftime("%m")
            self.post_to_gsheet(crm_id, discount_percent, voucher_list_and_external_code, customer_email, discount_code,
                                membership, before_external_voucher_usd_amount, device, phone, method,
                                formatted_date=formatted_date, month=month,
                                price_reducing_code=price_reducing_code, package_dict=package_dict,
                                lead_source=lead_source, order_id=order_no)

            self.save_payment(crm_id, lead_source, method.lower(),
                              user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                         'type': _type, 'country': customer_country},
                              payment_info=payment_info,
                              discount_info={'voucher': voucher_list_and_external_code, 'membership': membership,
                                             'amount': before_external_voucher_amount, 'currency': currency,
                                             'discount_code': discount_code,
                                             'price_reducing_code': price_reducing_code,
                                             'vnd': before_external_voucher_vnd_amount,
                                             'usd': before_external_voucher_usd_amount,
                                             'usd_ratio': ratio,
                                             },
                              campaign_info={},
                              package_dict=package_dict)

            if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
                if _type == 'DEAL':
                    zoho.update_payment_deal_on_zoho(crm_id, voucher_list_and_external_code, method)
                else:
                    # CRM: using vnd_amount before reduce by external vouchers
                    zoho.convert_lead_to_deal(crm_id, method, before_external_voucher_vnd_amount,
                                              customer_name, voucher_list_and_external_code, price_reducing_code=price_reducing_code)
            return voucher_list_and_external_code

        return voucher_util.get_voucher_list(order_no)

    def breakdown_voucher_list(self, voucher_list):
        elsa_voucher_list, external_codes = [], {}
        for item in voucher_list:
            _ = item.split('|||')
            if len(_) == 2:
                code, name = _
                if name in external_codes:
                    external_codes[name].append(code)
                else:
                    external_codes[name] = [code]
            else:
                elsa_voucher_list.append(item)
        return elsa_voucher_list, external_codes

    def generate_lottery_code(self, lead_id, deal_email, deal_name):
        # TODO: remove after event finish
        try:
            lead_info = zoho.get_lead_by_lead_id(lead_id)
            if lead_info:
                json_data = json.loads(lead_info)["data"][0]
                invite_id = json_data.get('invite_id')
                if invite_id:
                    referral_data = CampaignK12Registration.get_by_invite_id(invite_id)
                    if referral_data:
                        entry = CampaignK12EntryIDs.filter_update(deal_email, deal_name, referral_data)
                        # entry, _ = CampaignK12EntryIDs.get_or_create(deal_email=deal_email, deal_name=deal_name, camp_email_reg=referral_data)
                        referral_data.referrals_count += 1
                        referral_data.save()
                        data_email = {
                            "email": referral_data.email,
                            "name": referral_data.deal_name if referral_data.deal_name else referral_data.email,
                            "referrals_count": referral_data.referrals_count,
                            "invite_id": referral_data.invite_id,
                            "entry_id": entry.entry_id
                        }
                        self.send_email_entry(data_email)
        except Exception:
            logger.exception(f'generate_lottery_code for lead {lead_id}')

    @staticmethod
    def send_email_entry(data):
        plaintext = get_template(f'emails/campaign/k12/entries.txt')
        email_subject = f'{data["name"]} ơi, Bạn vừa nhận thêm 1 mã dự thưởng từ chương trình giới thiệu học viên "ELSA For Students"'
        template = f'emails/campaign/k12/entries.html'
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email_sender.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('K12 entry lottery',)
        )

    def _render(self, request, order_id, discount_code, vnd_amount, crm_id, method, c_email='', c_phone='', c_name='', country='VN', is_upgrade=False, **kwargs):
        _currency = 'IDR' if country == 'ID' else 'THB' if country == 'TH' else 'TWD' if country == 'TW' else 'HKD' if country == 'HK' else 'BRL' if country == 'BR' else 'JPY' if country == 'JP' else 'USD' if country == 'US' else 'VND'
        extra_error_message = ''
        if c_phone and country == 'VN':
            format_phone = utils.SMS.format_vn_phone(c_phone)
            if format_phone:
                c_phone = format_phone
            else:
                extra_error_message = "Số điện thoại của bạn không hợp lệ, chúng tôi không thể gửi mã kích hoạt qua số điện thoại bạn đã cung cấp!"

        page_template = self.get_template(country, discount_code, method)
        elsa_voucher_list, external_codes = [], {}
        package_dict = {}
        if not is_upgrade:
            try:
                voucher_info = voucher_util.wait_for_voucher_info(order_id)
                # voucher_info = {
                #     'Transaction_ID': '3360854000516104174_payoo_bef0',
                #     'membership_type': 'one_year_credit_nova_premium',
                #     'discount_code': 'VNKOL',
                #     'voucher': 'VNKOLGU4TGNJQGVRA (one year credit nova premium)',
                #     'discount_percent': '50',
                #     'customer_email': 'damthutrang2807@gmail.com',
                #     'date': '2025-02-07 06:40',
                #     'package_dict': {
                #         "one_year_credit_nova_premium": {
                #             "amount": "1705000",
                #             "quantity": "1",
                #             "product_type": "NOVA_PREMIUM",
                #             "price": "1705000",
                #             "usd": "67.47",
                #             "currency": "vnd",
                #             "vouchers": ["VNKOLGU4TGNJQGVRA"],
                #             "usd_ratio": "25270"
                #         }
                #     }
                # }
            except:
                logger.exception(f'wait_for_voucher on {method} thankyou api for lead {crm_id}')
                fail_template = 'pages/paypal-vn.html'
                if country != 'VN':
                    if country == 'TW':
                        fail_template = 'pages/payment/failure-tw.html'
                        result = request.GET.get('authorization_result', None)
                        if result is None:
                            self.payment_error_timeout_msg = '⚠️這筆付款沒有完成，請重新操作一次。'
                        elif result == '2':
                            self.payment_error_timeout_msg = '🚫付款未成功，請改用其他付款方式完成結帳。'
                        else:
                            self.payment_error_timeout_msg = '抱歉，系統處理時間過長，請聯絡客服尋求協助！'
                    else:
                        self.payment_error_timeout_msg = 'Sorry, the system is taking too long to process, please contact customer service for support!'
                return render(request, fail_template,
                            {"error_message": self.payment_error_timeout_msg, "currency": _currency, 'country': country, 'crm_id': crm_id, 'ENV_STAGE': settings.ELSA_STAGE})

            voucher_list = voucher_info['voucher'].split(', ')
            package_dict = voucher_info.get('package_dict', {})
            elsa_voucher_list, external_codes = self.breakdown_voucher_list(voucher_list)

            if discount_code == 'SUBSCRIPT':
                # wait for subsciption and show result if success, return voucher for manual redeem if false
                try:
                    self.wait_for_auto_redeem(order_id)
                    # subscribes_template = 'vn/subscribes/thankyou.html'
                    subscribes_template = 'pages/payment/subscribe_vn.html'
                    return render(request, subscribes_template,
                                {
                                    "amt": vnd_amount, "currency": "VND",
                                    "facebook_pixel": ["325175681738700"],
                                    "data_layer_id": crm_id, "data_layer_amount": vnd_amount,
                                    "method": method,
                                    "email": c_email,
                                    "message": extra_error_message,
                                    "phone": c_phone,
                                    "lead_source_config": {
                                        "titok_pixel": "C9UUI5BC77UDNJM2SIKG"
                                    },
                                })
                except:
                    logger.exception('wait_for_auto_redeem on payoo thankyou api')

            if discount_code in settings.YOLA_DISCOUNT_CODES or settings.YOLA_KEY_NAME in external_codes:
                page_template = settings.YOLA_TEMPLATE
            product_types = self.get_product_types(package_dict)
        else:
            if kwargs.get('membership'):
                membership = kwargs.get('membership')
                product_types = [product_code_to_product_type(membership, None)]
            else:
                product_types = ['ELSA_SPEAK', 'BUNDLE_ELSA_PRE_PRO']
        if c_name == '':
            c_name = 'quý khách hàng'
        customer_email = 'EMAIL'
        return render(request, page_template,
                      {
                          "voucher_list": elsa_voucher_list, "customer_email": customer_email, 'name': c_name,
                          "discount_code": discount_code, "is_auto_redeem": False,
                          "amt": vnd_amount, "currency": _currency,
                          "facebook_pixel": ["325175681738700"],
                          "data_layer_id": crm_id, "data_layer_amount": vnd_amount,
                          "method": method,
                          **external_codes,
                          "lead_source_config": {
                              "titok_pixel": "C9UUI5BC77UDNJM2SIKG"
                          },
                          "order_no": order_id,
                          "message": extra_error_message,
                          "email": c_email,
                          "phone": c_phone,
                          "product_types": ", ".join(product_types),
                          "package_dict": package_dict,
                          "is_upgrade": is_upgrade,
                      })

    def _render_without_voucher(self, request, **kwargs):
        page_template = self.get_template('GLOBAL')
        c_name = 'quý khách hàng'
        customer_email = 'EMAIL'
        return render(request, page_template,
                      {
                          "voucher_list": [], "customer_email": customer_email, 'name': c_name,
                          "discount_code": "", "is_auto_redeem": False,
                          "amt": 0, "currency": "",
                          "facebook_pixel": ["325175681738700"],
                          "data_layer_id": "", "data_layer_amount": 0,
                          "method": "",
                          "lead_source_config": {
                              "titok_pixel": "C9UUI5BC77UDNJM2SIKG"
                          },
                          "order_no": "",
                          "message": "",
                          "email": "",
                          "phone": "",
                          "product_types": "",
                          "package_dict": {},
                          "is_upgrade": False
                      })


class BasePaymentMultiVN(MultiMembership, BasePaymentViewVN):
    multiple_support = True

    @pf.run_async_in_thread
    def save_payment(self, crm_id, lead_source, method, user_info, payment_info, discount_info, campaign_info, package_dict={}, order_no=''):
        # logger.info(f'save_payment crm_id={crm_id}, lead_source={lead_source}, method={method}, user_info={user_info},'
        #             f'payment_info={payment_info}, discount_info={discount_info}, campaign_info={campaign_info}')
        try:
            lead_id = crm_id
            if user_info.get('type') == 'DEAL':
                lead_id = campaign_info.get('lead_id', '')
                if not lead_id:
                    lead_id = zoho.get_lead_from_deal_zoho(record_id=crm_id)
                    campaign_info['lead_id'] = lead_id
            web_tracking_lead_source = campaign_info.get('web_tracking_lead_source', '')
            if not web_tracking_lead_source:
                web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
                campaign_info['web_tracking_lead_source'] = web_tracking_lead_source

            user_info['crm_id'] = crm_id
            payment_info['method'] = method
            user_info['email'] = email_sender.hidden_email(user_info['email'])
            if user_info.get('type') == 'DEAL' and method.lower() == 'cod':
                # one deal one payment
                SuccessPayment.update_or_create(crm_id=crm_id, lead_source=lead_source, method=method,
                                                user_info=user_info,
                                                discount_info=discount_info, payment_info=payment_info,
                                                campaign_info=campaign_info)
            else:
                SuccessPayment.new(crm_id=crm_id, lead_source=lead_source, method=method, user_info=user_info,
                                   discount_info=discount_info, payment_info=payment_info,
                                   campaign_info=campaign_info)
            # Send data to direct-sales server
            # send_data_to_dsm_server(crm_id=crm_id, lead_source=lead_source, method=method.lower(),
            #                         user_info=user_info, discount_info=discount_info)  # stop it

            # For VN only
            membership = discount_info.get('membership', '')
            discount_code = discount_info.get('discount_code', '')
            price_reducing_code = discount_info.get('price_reducing_code', '')
            # discount_first = DiscountFirst(discount_info.get('discount_code'), 'vnd')
            price = float(discount_info.get('vnd', 0))
            if not price:
                price = self.convert_usd_to_vnd(discount_info.get('usd'))
            # discount_price, list_price = discount_first.get_price_info(None, membership)

            vat = OrderVAT.get(crm_id)
            if vat is None:
                vat = OrderVAT.get(lead_id)

            if vat is not None and not vat.is_tracked:
                try:
                    payment_method = user_info.get('cod_partner') if method == 'cod' else method
                    now = datetime.datetime.now()
                    formatted_date = now.strftime("%Y-%m-%d")
                    if not package_dict:
                        package_dict = self.get_package_dict(membership=membership,
                                                             discount_code=discount_code,
                                                             currency='vnd',
                                                             price_reducing_code=price_reducing_code,
                                                             convert_to_usd=False)
                    # print(f'package_dict: {package_dict}')
                    gsheet.post_to_tracking_vat(vat_address=vat.address,
                                                vat_company=vat.company,
                                                vat_email=vat.email,
                                                vat_name=vat.name,
                                                vat_number=vat.number,
                                                payment_method=payment_method,
                                                membership=membership,
                                                base_price=price,
                                                quantity=1,
                                                total_price=price,
                                                deal_date=formatted_date,
                                                package_dict=package_dict, order_no=order_no,
                                                )
                    vat.is_tracked = True
                    vat.save()
                except:
                    logger.error('post_to_tracking_vat fail')

            # _discount = self.get_discount_percent(discount_info.get('discount_code'), 'vnd', price, membership)
            payment_info = {
                'membership': membership,
                'price': price,
                'discount': discount_info.get('discount_percent', 0),
                'phone': user_info.get('phone'),
                'name': user_info.get('name'),
                'email': user_info.get('email'),
                'package_dict': package_dict
            }
        except Exception as eee:
            email_sender.send_mail(settings.ADMIN_MAILS, 'Success payment saving', f'Error: {eee}', bcc_to_admins=False)
            logger.exception('save_payment')
            raise

    def validate_membership(self, membership, membership_dict=None):
        memberships = membership_dict if membership_dict else self.break_memberships(membership)
        for key in memberships:
            if key not in PACKAGES or type(memberships[key]) is not int:
                return False
        return True

    def gen_voucher_list(self, membership, quantity, discount_percent, discount_code, amt,
                         price_reducing_code='', method='momo/payoo', lead_source='', discount_second=None, site_code='',
                         currency='vnd', is_upgrade=False, is_rerun=False,
                         mode_multiple_onetime=False, multiple_onetime_type=''):
        voucher_list = {}
        code = None
        if not discount_second and price_reducing_code:
            discount_second = DiscountSecond(price_reducing_code)
        memberships = self.break_memberships(membership)
        total_amt = 0
        total_quantity = 0
        remaining_amt = amt
        for name in memberships:
            _, vn_amount_order = self.get_base_amount_single(name, discount_code=discount_code, currency=currency)
            if discount_second and discount_second.calculating_code:
                vn_amount_order = discount_second.price(discount_code, currency, name)
            if is_rerun:
                vn_amount_order = amt
            usd_amount_order = self.convert_to_usd(vn_amount_order, currency)
            if method == 'cod':
                # IMPORTANT: COD price is dealing price, it is not the same with config price (usually smaller)
                # case 0: 1 package
                # case 2: multiple packages. TODO: allocate right amount money to each voucher
                usd_amount_order = min(remaining_amt, usd_amount_order)
                remaining_amt = max(0, remaining_amt - usd_amount_order)
            total_amt += vn_amount_order * memberships[name]
            total_quantity += memberships[name]
            _discount_percent = self.get_discount_percent(discount_code, currency, float(vn_amount_order), name)
            gen_voucher_list = {}
            if name == "lifetime_membership_ai_role_play_sa" and not is_upgrade and currency == 'vnd':
                gen_voucher_list = {'lifetime_membership_ai_role_play_sa': ['']}
            else:
                logger.info(f'VN - generate voucher for {name} with {usd_amount_order} usd, currency {currency}')
                if len(memberships) == 1 and usd_amount_order != amt:
                    usd_amount_order = amt

                gen_voucher_list = self._gen_voucher_list(name, memberships[name],
                                                         _discount_percent, discount_code,
                                                         usd_amount_order, method=method,
                                                         price_reducing_code=price_reducing_code,
                                                         discount_second=discount_second, site_code=site_code,
                                                         mode_multiple_onetime=mode_multiple_onetime,
                                                         multiple_onetime_type=multiple_onetime_type)
            voucher_list.update(gen_voucher_list)
        try:
            if self.convert_to_usd(total_amt, currency) > float(amt):
                logger.warning(f'VN - generate voucher - amount of money: {amt} usd < {total_amt} vnd'
                               f'{discount_code} {price_reducing_code}')
            if total_quantity > 1:
                logger.info(f'VN - generate multi voucher {total_quantity}')
        except:
            pass
        return voucher_list

    def success_payment(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                        lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
                        method, payment_info, check_voucher_created=True, is_rerun=False):
        logger.info(f'FAMILY PLAN: success_payment')
        voucher_created = False
        if check_voucher_created:
            try:
                voucher_created = voucher_util.check_voucher_created(order_no)
            except Exception as e:
                logger.exception("check_voucher_created {}".format(order_no))

        if not voucher_created:
            ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
            logger.info(f'success_payment convert currency: crm_id={crm_id}, ratio={ratio}, usd_amount={usd_amount}, currency={currency}')
            currency_check = currency_mapping(currency).lower()
            _ratio = 1
            if currency_check == 'vnd':
                vnd_amount = amount
            elif currency_check == 'thb':
                try:
                    _ratio = configuration().get('THBVND') or settings.CRM_THB_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert thb to vnd')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'idr':
                try:
                    _ratio = configuration().get('IDRVND') or settings.CRM_IDR_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert idr to vnd')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'twd':
                try:
                    _ratio = configuration().get('TWDVND') or settings.CRM_TWD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert twd to vnd')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'hkd':
                try:
                    _ratio = configuration().get('HKDVND') or settings.CRM_HKD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert hkd to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'jpy':
                try:
                    _ratio = configuration().get('JPYVND') or settings.CRM_JPY_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert jpy to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'usd':
                try:
                    _ratio = configuration().get('USDVND') or settings.CRM_USD_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert usd to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            elif currency_check == 'brl':
                try:
                    _ratio = configuration().get('BRLVND') or settings.CRM_BRL_VND_RATIO
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception('payment convert brl to vnd 1')
                    vnd_amount = self.convert_usd_to_vnd(usd_amount)
            else:
                if currency_check != 'usd':
                    logger.info(f'{crm_id} convert other currency to vnd, currency: {currency_check}')
                    try:
                        currency_rate = currency_check.upper() + 'VND'
                        _ratio = configuration().get(currency_rate)
                        vnd_amount = int(amount * _ratio)
                    except:
                        logger.exception(f'payment convert {currency_check} to vnd')
                        pass
                vnd_amount = self.convert_usd_to_vnd(usd_amount)

            external_vouchers = []
            data_order = payment_info.get('data_order', {})
            site_code = data_order.get('site_code', '')
            is_upgrade = data_order.get('is_upgrade', False)
            if currency.lower() == 'vnd':
                external_vouchers = data_order.get('check_external_vouchers', [])

            if len(external_vouchers) > 0:
                self.mark_used_external_voucher(external_vouchers=external_vouchers, order_no=order_no,
                                                amount=vnd_amount)
                total_external_amount = sum([val['total_amount'] for val in external_vouchers])
                # get amount before discount
                before_external_voucher_vnd_amount = int(vnd_amount) + int(total_external_amount)
                before_external_voucher_ratio, before_external_voucher_usd_amount = self.ratio_convert_to_usd(
                    before_external_voucher_vnd_amount, currency)
                before_external_voucher_amount = before_external_voucher_vnd_amount
            else:
                before_external_voucher_usd_amount = usd_amount
                before_external_voucher_vnd_amount = vnd_amount
                before_external_voucher_amount = amount


            if not discount_code:
                discount_code = 'VNTEL'
            combo = None
            if data_order.get('combo'):
                combo = Combo.get_combo_by_id(data_order.get('combo'))
            package_dict = {}
            if combo is None:
                discount_percent = self.get_discount_percent(discount_code, currency, before_external_voucher_amount,
                                                             membership)
                if price_reducing_code:
                    DiscountCode.count_apply(price_reducing_code)
                discount_second = DiscountSecond(price_reducing_code)
                discount_second.mark_unique_code_used(membership=membership, method=method,
                                                      price=amount, prefix=discount_code, lead_source=lead_source)
                logger.info(f'VN - generate voucher for {membership} with {before_external_voucher_usd_amount} usd, currency {currency}')
                mode_multiple_onetime = data_order.get('mode_multiple_onetime', False)
                multiple_onetime_type = data_order.get('multiple_onetime_type', '') or ''
                self.voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                                          before_external_voucher_usd_amount,
                                                          price_reducing_code=price_reducing_code,
                                                          method=method.lower(), lead_source='',
                                                          discount_second=discount_second, site_code=site_code,
                                                          mode_multiple_onetime=mode_multiple_onetime,
                                                          multiple_onetime_type=multiple_onetime_type,
                                                          currency=currency, is_upgrade=is_upgrade, is_rerun=is_rerun)
                # self.voucher_dict = {'one_year_credit_bundle_elsa_professional': ['THTELHFRGGNTFHA2Q']}
                self.retrieve_external_code(discount_code, lead_source, membership, order_no)

                if method == settings.BOTCAKE_MOMO_METHOD:
                    # BOTCAKE_MOMO_METHOD: 1 single package + custom price
                    memberships = self.break_memberships(membership)  # memberships: {'one_year_credit': 1}

                    for name in memberships:
                        package_dict[name] = {
                                'quantity': quantity,
                                'price': before_external_voucher_vnd_amount,
                                'amount': before_external_voucher_vnd_amount,
                                'currency': currency,
                                'vouchers': self.voucher_dict[name],
                                'usd': before_external_voucher_usd_amount,
                                'usd_ratio': ratio,
                                'product_type': product_code_to_product_type(name, None)
                            }
                else:
                    multi_membership = MultiMembership()
                    # this logic is not really correct in case multiple + BOGO: bonus vouchers can join the normal membership
                    # TODO: UPDATE
                    package_dict = multi_membership.get_package_dict(membership=membership,
                                                                     discount_code=discount_code,
                                                                     currency=currency,
                                                                     price_reducing_code=price_reducing_code,
                                                                     voucher_dict=self.voucher_dict,
                                                                     external_vouchers=external_vouchers,
                                                                     )

                for name in self.external_codes:
                    package_dict[name] = {
                        'quantity': 1,
                        'price': 0,
                        'amount': 0,
                        'currency': currency,
                        'vouchers': self.external_codes[name],
                        'usd': 0,
                        'usd_ratio': 1,
                        'product_type': 'EXTERNAL_CODES'
                    }

            else:
                # combo do support second discount for now
                # allow second discount on combo (calculate reducing money on each product)
                # do not support bogo settings (but can be bogo by itself: one product price = 0)
                discount_percent = 100 - round(float(amount) * 100 / combo.get_base_amount())
                discount_second = None
                if combo.allow_discount:
                    if price_reducing_code:
                        DiscountCode.count_apply(price_reducing_code)
                    discount_second = DiscountSecond(price_reducing_code)
                    discount_second.mark_unique_code_used(membership=membership, method=method,
                                                      price=amount, prefix=discount_code, lead_source=lead_source)
                _ = combo.data
                self.voucher_dict = {}
                for product in _:
                    if _[product].get('product_type') == BasicProductType.ELSA_ACTIVATION_CODE:
                        if discount_second and discount_second.calculating_code:
                            _amount = discount_second.price_combo(combo.combo_currency, product,
                                                                  float(_[product]['price']))
                        else:
                            _amount = float(_[product]['price'])
                        ratio, usd_amount_order = self.ratio_convert_to_usd(_amount,
                                                                            combo.combo_currency)
                        mode_multiple_onetime = data_order.get('mode_multiple_onetime', False)
                        multiple_onetime_type = data_order.get('multiple_onetime_type', '') or ''
                        voucher_dict = voucher_util.gen_voucher_list(product, int(_[product]['quantity']),
                                                                     _[product]['discount_percent'],
                                                                     combo.combo_prefix or 'VNTEL',
                                                                     usd_amount_order, site_code=site_code,
                                                                     mode_multiple_onetime=mode_multiple_onetime,
                                                                     multiple_onetime_type=multiple_onetime_type)
                        self.voucher_dict.update(voucher_dict)
                        package_dict[product] = {
                            'quantity': int(_[product]['quantity']),
                            'price': float(_[product]['price']),
                            'amount': int(_[product]['quantity']) * _amount,
                            'currency': currency,
                            'vouchers': voucher_dict[product],
                            'usd': int(_[product]['quantity']) * usd_amount_order,
                            'usd_ratio': ratio,
                            'product_type': product_code_to_product_type(product, None)
                        }
                    if _[product].get('product_type') == BasicProductType.YOLA_ACTIVATION_CODE:
                        ratio, usd_amount_order = self.ratio_convert_to_usd(float(_[product]['price']),
                                                                            combo.combo_currency)
                        for i in range(int(_[product]['quantity'])):
                            yola_obj = YolaActivationCode.get_next_one(referent_id=order_no, code_type=product)
                            if settings.YOLA_KEY_NAME not in self.external_codes:
                                self.external_codes[settings.YOLA_KEY_NAME] = [yola_obj.code] if yola_obj else []
                            else:
                                self.external_codes[settings.YOLA_KEY_NAME].extend([yola_obj.code])
                        package_dict[settings.YOLA_KEY_NAME] = {
                            'quantity': int(_[product]['quantity']),
                            'price': float(_[product]['price']),
                            'amount': int(_[product]['quantity']) * float(_[product]['price']),
                            'currency': currency,
                            'vouchers': self.external_codes[settings.YOLA_KEY_NAME],
                            'usd': int(_[product]['quantity']) * usd_amount_order,
                            'usd_ratio': ratio,
                            'product_type': 'EXTERNAL_CODES'
                        }

            lang = 'vi' if customer_country == 'VN' else 'en'
            if len(list(self.voucher_dict.keys())) > 1:
                voucher_list = self.list_from_dict(self.voucher_dict, add_membership_info=True, lang=lang)
            else:
                voucher_list = self.list_from_dict(self.voucher_dict, add_membership_info=True, lang=lang)
            # self.retrieve_external_code(discount_code, lead_source, membership, order_no)
            dynamo_voucher_list = []
            voucher_list_and_external_code = []
            for v in voucher_list:
                dynamo_voucher_list.append(v)
                voucher_list_and_external_code.append(v)
            for _membership, _list in self.external_codes.items():
                dynamo_voucher_list += [f'{code}|||{_membership}' for code in _list]
                voucher_list_and_external_code += [f'{code} ({_membership.replace("_", "")})' for code in _list]
            try:
                voucher_util.post_to_dynamodb(order_no, discount_percent, dynamo_voucher_list, customer_email,
                                            str(discount_code),
                                            str(membership), package_dict=package_dict)
            except Exception as e:
                logger.exception(f'post_to_dynamodb fail for order {order_no}: {e}')
                pass
            if discount_code == 'SUBSCRIPT':
                # auto redeem
                self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
            else:
                product_types = self.get_product_types(package_dict)
                self.send_email(customer_name, customer_email, voucher_list,
                                discount_code, customer_country,
                                **self.bonus(price_reducing_code, membership=membership),
                                **self.external_codes,
                                membership=membership,
                                package_name=ORDER_DESCRIPTION.get(lang, {}).get(membership, membership),
                                product_types=product_types,
                                mode_multiple_onetime=data_order.get('mode_multiple_onetime', False),
                                multiple_onetime_type=data_order.get('multiple_onetime_type', ''),
                                family_member_count=voucher_util.get_group_slot(membership))
                if 'BUNDLE_ELSA_PROFESSIONAL' in product_types:
                    self.send_email_presale(customer_name, customer_email, discount_code, customer_country)

                if phone and customer_country == 'VN' and 'lifetime_membership_ai_role_play_sa' not in membership:
                    try:
                        for _membership, _voucher_list in self.voucher_dict.items():
                            fpt.send_to_fpt(customer_name, customer_email, _voucher_list,
                                            phone, str(_membership), method)
                        for _membership, _voucher_list in self.external_codes.items():
                            if _membership == settings.YOLA_KEY_NAME:
                                try:
                                    format_phone = utils.SMS.format_vn_phone(phone)
                                    if format_phone:
                                        utils.SMS.send_sms(format_phone,
                                                        f"ELSA kinh gui ma kich hoat YOLA: {','.join(_voucher_list)}")
                                except:
                                    pass
                            # fpt.send_to_fpt(customer_name, customer_email, _voucher_list,
                            #                 phone, str(_membership), method)  # confuse users
                    except Exception as e:
                        logger.exception(f'send_to_fpt({customer_name}, {customer_email}, {voucher_list}, {phone}, {membership}, {method})')
                        pass

            if method == "shopee":
                co_funding = payment_info.get("data", {}).get("co_funding", None)
                if co_funding:
                    redeemed_promotion_amount = co_funding.get("redeemed_promotion_amount", 0)
                    if redeemed_promotion_amount > 0:
                        before_external_voucher_amount -= redeemed_promotion_amount/100
                        before_external_voucher_vnd_amount -= redeemed_promotion_amount/100
                        _ratio_before_external, _before_usd_amount = self.ratio_convert_to_usd(before_external_voucher_amount, currency)

                        first_package = next(iter(package_dict.keys()))
                        package_dict[first_package]['amount'] -= redeemed_promotion_amount/100
                        _ratio_first, _first_package_amount_usd = self.ratio_convert_to_usd(package_dict[first_package]['amount'], currency)
                        package_dict[first_package]['usd'] = _first_package_amount_usd
                        before_external_voucher_usd_amount = _before_usd_amount

            now = datetime.datetime.now()
            formatted_date = now.strftime("%Y-%m-%d")
            month = now.strftime("%m")
            if customer_country == 'US':
                self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list_and_external_code, customer_email, discount_code,
                                  membership, before_external_voucher_usd_amount, formatted_date=formatted_date, device=device,
                                  package_dict=package_dict, country=customer_country, language='us')
            else:
                self.post_to_rev_tracking_vietnam(crm_id, discount_percent, voucher_list_and_external_code, customer_email, discount_code,
                                              membership, before_external_voucher_usd_amount, device, phone, method,
                                              formatted_date=formatted_date, month=month,
                                              price_reducing_code=price_reducing_code, package_dict=package_dict,
                                              lead_source=lead_source, order_id=order_no)
            self.post_to_gsheet_vietnam(crm_id, discount_percent, voucher_list_and_external_code, customer_email, str(discount_code),
                                        str(membership), before_external_voucher_usd_amount, device, phone, method,
                                        formatted_date=formatted_date, month=month,
                                        price_reducing_code=price_reducing_code, package_dict=package_dict,
                                        lead_source=lead_source, order_id=order_no)

            self.save_payment(crm_id, lead_source, method.lower(),
                              user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                         'type': _type, 'country': customer_country},
                              payment_info=payment_info,
                              discount_info={'voucher': voucher_list_and_external_code, 'membership': membership,
                                             'external_codes': self.external_codes,
                                             'amount': before_external_voucher_amount, 'currency': currency,
                                             'discount_code': discount_code,
                                             'price_reducing_code': price_reducing_code,
                                             'vnd': before_external_voucher_vnd_amount,
                                             'usd': before_external_voucher_usd_amount,
                                             'usd_ratio': ratio,
                                             'discount_percent': discount_percent,
                                             },
                              campaign_info={},
                              package_dict=package_dict, order_no=order_no)

            if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
                if _type == 'DEAL':
                    zoho.update_payment_deal_on_zoho(crm_id, voucher_list, method, before_external_voucher_vnd_amount, amount, order_no, currency_check, _ratio)
                else:
                    # CRM: using vnd_amount before reduce by external vouchers
                    logger.info(f'success_payment: package_dict={package_dict}, crm_id={crm_id}')
                    zoho.convert_lead_to_deal(crm_id, method, before_external_voucher_vnd_amount,
                                              customer_name, voucher_list_and_external_code,
                                              price_reducing_code=price_reducing_code, country_amount=amount, invoice_id=order_no, currency=currency_check, exchange_rate=_ratio, package_dict=package_dict, phone=phone, email=customer_email)
            return voucher_list_and_external_code

        return voucher_util.get_voucher_list(order_no)


    def success_payment_upgrade(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone, lead_source, discount_code, membership, quantity, amount, currency, device, method, payment_info):

        ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
        currency_check = currency_mapping(currency).lower()
        _ratio = 1
        if currency_check == 'vnd':
            vnd_amount = amount
        elif currency_check == 'thb':
            try:
                _ratio = configuration().get('THBVND') or settings.CRM_THB_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert thb to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'idr':
            try:
                _ratio = configuration().get('IDRVND') or settings.CRM_IDR_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert idr to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'twd':
            try:
                _ratio = configuration().get('TWDVND') or settings.CRM_TWD_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert twd to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'jpy':
            try:
                _ratio = configuration().get('JPYVND') or settings.CRM_JPY_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert jpy to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'usd':
            try:
                _ratio = configuration().get('USDVND') or settings.CRM_USD_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert usd to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'sgd':
            try:
                _ratio = configuration().get('SGDVND') or settings.CRM_SGD_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert sgd to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        elif currency_check == 'brl':
            try:
                _ratio = configuration().get('BRLVND') or settings.CRM_BRL_VND_RATIO
                vnd_amount = int(amount * _ratio)
            except:
                logger.exception('payment convert brl to vnd')
                vnd_amount = self.convert_usd_to_vnd(usd_amount)
        else:
            if currency_check != 'usd':
                try:
                    currency_rate = currency_check.upper() + 'VND'
                    _ratio = configuration().get(currency_rate)
                    vnd_amount = int(amount * _ratio)
                except:
                    logger.exception(f'payment convert {currency_check} to vnd')
                    pass
            vnd_amount = self.convert_usd_to_vnd(usd_amount)

        external_vouchers = []
        data_order = payment_info.get('data_order', {})
        if currency.lower() == 'vnd':
            external_vouchers = data_order.get('check_external_vouchers', [])

        if len(external_vouchers) > 0:
            self.mark_used_external_voucher(external_vouchers=external_vouchers, order_no=order_no,
                                            amount=vnd_amount)
            total_external_amount = sum([val['total_amount'] for val in external_vouchers])
            # get amount before discount
            before_external_voucher_vnd_amount = int(vnd_amount) + int(total_external_amount)
            before_external_voucher_ratio, before_external_voucher_usd_amount = self.ratio_convert_to_usd(
                before_external_voucher_vnd_amount, currency)
            before_external_voucher_amount = before_external_voucher_vnd_amount
        else:
            before_external_voucher_usd_amount = usd_amount
            before_external_voucher_vnd_amount = vnd_amount
            before_external_voucher_amount = amount


        if not discount_code:
            discount_code = 'VNTEL'
        package_dict = {}
        discount_percent = self.get_discount_percent(discount_code, currency, before_external_voucher_amount, membership)

        lang = 'vi' if customer_country == 'VN' else 'en'

        user_id = data_order.get('user_id', '')
        site_code = data_order.get('site_code', '')
        method = data_order.get('method', '')
        if not user_id:
            logger.error("Your session is expired, Please back to profile page and try again!")
            try:
                price_reducing_code = ''
                return self.success_payment(order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                    lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device, method, payment_info)
            except Exception as ex:
                logger.error(ex)
                raise ex

        memberships = self.break_memberships(membership)
        membership_ = list(memberships.keys())[0]
        product_type = product_code_to_product_type(membership_, None)
        # auto redeem.
        try:
            voucher_info = self.auto_redeem_upgrade(discount_code, membership, user_id, before_external_voucher_usd_amount, product_type, site_code, discount_percent, payment_channel=method)
            logger.info(f"voucher info: {voucher_info}")
            if voucher_info:
                voucher_list = voucher_info.get('voucher', '').split(', ')
            else:
                logger.error("auto redeem incompleted!")
                voucher_list = ['']
        except:
            logger.error("can not auto redeem")
            voucher_list = ['']

        package_dict[membership_] = {
                    'quantity': 1,
                    'price': float(amount),
                    'amount': before_external_voucher_amount,
                    'currency': currency,
                    'vouchers': voucher_list,
                    'product_type': product_type,
                    'usd': before_external_voucher_usd_amount,
                    'usd_ratio': ratio
                }

        added_external_voucher = False
        if currency.lower() == 'vnd' and not added_external_voucher and len(external_vouchers) > 0:
            format_external_vouchers = {}
            for val in external_vouchers:
                format_external_vouchers[val['provider']] = {
                    "vouchers": val["valid_vouchers_str"],
                    "amount": val["total_amount"],
                }
            package_dict[membership_]['external_vouchers'] = format_external_vouchers
            added_external_voucher = True
        voucher_util.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email,
                                          str(discount_code),
                                          str(membership), package_dict=package_dict)

        self.send_email(customer_name, customer_email, [],
                        discount_code, customer_country,
                        membership=membership,
                        package_name=ORDER_DESCRIPTION.get(lang, {}).get(membership, membership),
                        is_upgrade=True, product_type=product_type
        )

        if phone and customer_country == 'VN':
            try:
                format_phone = utils.SMS.format_vn_phone(phone)
                if format_phone:
                    utils.SMS.send_sms(format_phone, f"Tai khoan cua ban da duoc nang cap, vui long dang nhap lai tren app de trai nghiem.")
            except:
                pass

        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")
        self.post_to_rev_tracking_vietnam(crm_id, discount_percent, [''], customer_email, discount_code,
                                            membership, before_external_voucher_usd_amount, device, phone, method,
                                            formatted_date=formatted_date, month=month,
                                            price_reducing_code='', package_dict=package_dict,
                                            lead_source=lead_source, order_id=order_no)
        self.post_to_gsheet_vietnam(crm_id, discount_percent, [], customer_email, str(discount_code),
                                    str(membership), before_external_voucher_usd_amount, device, phone, method,
                                    formatted_date=formatted_date, month=month,
                                    price_reducing_code='', package_dict=package_dict,
                                    lead_source=lead_source, order_id=order_no)

        self.save_payment(crm_id, lead_source, method.lower(),
                            user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                        'type': _type, 'country': customer_country},
                            payment_info=payment_info,
                            discount_info={'voucher': [], 'membership': membership,
                                            'external_codes': self.external_codes,
                                            'amount': before_external_voucher_amount, 'currency': currency,
                                            'discount_code': discount_code,
                                            'price_reducing_code': '',
                                            'vnd': before_external_voucher_vnd_amount,
                                            'usd': before_external_voucher_usd_amount,
                                            'usd_ratio': ratio,
                                            'discount_percent': discount_percent,
                                            },
                            campaign_info={},
                            package_dict=package_dict, order_no=order_no)

        if not crm_id.startswith(settings.NON_ZOHO_PREFIX):
            if _type == 'LEAD':
                # CRM: using vnd_amount before reduce by external vouchers
                logger.info(f"Before convert lead {crm_id}, package_dict: {package_dict}")
                zoho.convert_lead_to_deal(crm_id, method, before_external_voucher_vnd_amount,
                                            customer_name, voucher_list,
                                            price_reducing_code='', country_amount=amount, invoice_id=order_no, currency=currency_check, exchange_rate=_ratio, package_dict=package_dict, phone=phone, email=customer_email)
        return voucher_list


class Fundiin(BasePaymentMultiVN):
    def get(self, request):
        # Thank you
        page_template = 'pages/payment/fundiin-vn.html'

        order_no = request.GET.get('o', '')
        if order_no != '':
            message = f"Đăng ký trả góp thành công. Yêu cầu của bạn đang được xử lý.<br>Chúng tôi sẽ gửi thông tin kích hoạt qua email và số điện thoại của bạn sau khi bạn thanh toán thành công"
        else:
            message = "Đăng ký trả góp không thành công. Hãy liên hệ bộ phân chăm sóc để được hỗ trợ"
        return render(request, page_template, {
            "message": message,
            "method": "Fundiin",
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', 'VND').upper(),
        })


class MomoReturn(BasePaymentMultiVN):
    _tweak = payment_portal.MomoTweak
    _method = settings.MOMO_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'
    page_template = 'pages/payment/new-vn.html'
    code_result_key = 'errorCode'

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from momo portal
        :return:
        """
        country = get_ip(request)
        # page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        data_get = request.GET.dict()
        # if not self.check_signature(data_get):
        #     return render(request, fail_template,
        #                   {"error_message": "Your payment did not go through. Please try again"})
        errorCode = data_get.get(self.code_result_key) or data_get.get('resultCode') or ''
        order_id = data_get.get('orderId', '')
        amount = data_get.get('amount', '')
        if str(errorCode) == '0':
            try:
                crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                    self._tweak.get_user_info_v2(order_id)
                encrypt_order_email_md5(order_id, self._tweak)
                if lead_source == 'CB_Direct':
                    return redirect('https://m.me/elsaspeakvn?ref=thank-you')
                return self._render(request, order_id, discount_code, amount, crm_id, self._method.lower(),
                                c_email=payer_email, c_phone=phone, is_upgrade=is_upgrade, membership=membership)
            except:
                return self._render_without_voucher(request)
        else:
            message = data_get.get("message", "")
            return render(request, fail_template,
                          {"error_message": f"{message} Your payment did not go through. Please try again."})

    def check_signature(self, data_post):
        partnerCode = data_post.get('partnerCode', '')
        accessKey = data_post.get('accessKey', '')
        requestId = data_post.get('requestId', '')
        amount = data_post.get('amount', '')
        order_no = data_post.get('orderId', '')
        orderInfo = data_post.get('orderInfo', '')
        orderType = data_post.get('orderType', '')
        transId = data_post.get('transId', '')
        message = data_post.get('message', '')
        localMessage = data_post.get('localMessage', '')
        responseTime = data_post.get('responseTime', '')
        errorCode = data_post.get(self.code_result_key, '')
        payType = data_post.get('payType', '')
        extraData = data_post.get('extraData', '').strip()
        signature = data_post.get('signature', '')

        serectkey = settings.MOMO_SECRET_KEY
        rawSignature = f"partnerCode={partnerCode}&accessKey={accessKey}&requestId={requestId}&amount={amount}&orderId={order_no}&orderInfo={orderInfo}&orderType={orderType}&transId={transId}&message={message}&localMessage={localMessage}&responseTime={responseTime}&errorCode={errorCode}&payType={payType}&extraData={extraData}"

        h = hmac.new(serectkey.encode(), rawSignature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()

        if signature != check_signature:
            logger.warning(
                f'MomoReturn check signature failed: signatue ({signature}) != check_signature ({check_signature})')
            return False
        else:
            return True


    def process(self, request, data_post):
        # device = get_device(request)
        # logger.debug("device: ", device)

        page_template = self.page_template
        errorCode = data_post.get('errorCode', '0')
        order_no = data_post.get('orderId', '')
        amount = data_post.get('amount', '')

        if not self.check_signature(data_post):
            logger.warning(f'MomoReturn check signature: Signature invalid!')
            return render(request, page_template,
                          {"error_message": "Signature invalid! Please try again"})
        if str(errorCode) == '0':
            result = self.process_successful_case(request, order_no, amount, data_post)
            return result
        else:
            logger.warning(f'Payment by Momo unsuccess with errorCode {errorCode}')
            return render(request, page_template,
                          {"error_message": "Your payment did not go through. Please try again"})

    def process_successful_case(self, request, order_no, amount, data_post):
        logger.info(f'Momo notify is handling for order_no {order_no}')
        try:
            # voucher_created = voucher_util.check_voucher_created(order_id)
            voucher_list = voucher_util.get_voucher_list(order_no)
        except Exception as e:
            logger.exception("/notify_momo: check_voucher_created {}".format(order_no))
            voucher_list = False
        vnd_amount = amount
        crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
            self._tweak.get_user_info_v2(order_no)
        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method
            currency = self._default_currency
            customer_email = payer_email
            customer_name = name
            payment_info = {
                'data': data_post,
                'data_order': self._tweak.get_data(order_no),
            }

            if is_upgrade:
                vouchers = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, self._country_code, customer_email, phone, lead_source, discount_code, membership, quantity, vnd_amount, currency.lower(), device, method, payment_info)
                return render(request, self.page_template,
                            {"vouchers": vouchers, "customer_email": customer_email, 'name': name,
                            'discount_code': discount_code, "is_auto_redeem": True,
                            "data_layer_id": crm_id, "data_layer_amount": vnd_amount, "is_upgrade": True})
            else:
                voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                    customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership,
                                                    quantity,
                                                    vnd_amount, currency.lower(),
                                                    device, method, payment_info, check_voucher_created=False)
                name = 'quý khách hàng'
                customer_email = 'EMAIL'
                return render(request, self.page_template,
                            {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                            'discount_code': discount_code, "is_auto_redeem": False,
                            "data_layer_id": crm_id, "data_layer_amount": vnd_amount})
        else:
            name = 'quý khách hàng'
            customer_email = 'EMAIL'
            return render(request, self.page_template,
                          {"voucher_list": voucher_list, "customer_email": customer_email, 'name': name,
                           'discount_code': 'discount_code', "is_auto_redeem": False,
                           "data_layer_id": crm_id, "data_layer_amount": vnd_amount})

    def gen_voucher_for_new_case(self, order_no, crm_id, membership, quantity, discount_percent, discount_code,
                                 amount, vnd_amount, price_reducing_code, lead_source,
                                 customer_name, phone, customer_email, device="!iPhone",
                                 data_type="LEAD", data_post=None):
        payment_info = {
            'data': data_post or {},
            'data_order': self._tweak.get_data(order_no),
        }
        method = self._method
        currency = self._default_currency
        voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                            customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership,
                                            quantity,
                                            vnd_amount, currency.lower(),
                                            device, method, payment_info, check_voucher_created=False)

        return voucher_list

    def post(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST.dict())}')
        try:
            result = self.process(request, request.POST.dict())
            return HttpResponse(content=result)
        except Exception as e:
            logger.exception(f'MomoReturn exception: {str(e)}')
            raise e


class MomoPostPaidNotify(MomoReturn):
    _method = settings.MOMO_POSTPAID_METHOD
    code_result_key = 'resultCode'  # https://developers.momo.vn/v3/vi/docs/payment/api/result-handling/resultcode/

    def post(self, request):
        logger.info(f'MomoReturn Post :: {dict(request.POST.dict())}')
        try:
            result = self.process(request, json.loads(request.body.decode('utf-8')))
            return HttpResponse(content=result)
        except:
            logger.exception(f'MomoReturn Post :: {dict(request.POST.dict())}')
            raise

    def check_signature(self, data_post):
        #  https://developers.momo.vn/v3/vi/docs/payment/api/buynowpaylater/pay-later/#xử-lý-kết-quả-thanh-toán
        # https://developers.momo.vn/v3/vi/docs/payment/api/result-handling/notification/#processing-payment-result
        partnerCode = data_post.get('partnerCode', '')
        requestId = data_post.get('requestId', '')
        amount = data_post.get('amount', '')
        orderId = data_post.get('orderId', '')
        orderInfo = data_post.get('orderInfo', '')
        orderType = data_post.get('orderType', '')
        transId = data_post.get('transId', '')
        message = data_post.get('message', '')
        localMessage = data_post.get('localMessage', '')
        responseTime = data_post.get('responseTime', '')
        resultCode = data_post.get(self.code_result_key, '')
        payType = data_post.get('payType', '')
        extraData = data_post.get('extraData', '').strip()
        signature = data_post.get('signature', '')

        serectkey = settings.MOMO_SECRET_KEY
        access_key = settings.MOMO_ACCESS_KEY
        raw_signature = f'accessKey={access_key}&amount={amount}&extraData={extraData}&message={message}' \
                        f'&orderId={orderId}&orderInfo={orderInfo}&orderType={orderType}&partnerCode={partnerCode}' \
                        f'&payType={payType}&requestId={requestId}&responseTime={responseTime}&' \
                        f'resultCode={resultCode}&transId={transId}'

        # print('MomoReturn rawSignature {}'.format(raw_signature))
        h = hmac.new(serectkey.encode(), raw_signature.encode(), hashlib.sha256)
        check_signature = h.hexdigest()

        if signature != check_signature:
            logger.warning(
                f'MomoReturn Post :: signature {signature} != check_signature {check_signature}')
            return False
        else:
            logger.warning(
                f'MomoReturn Post :: signature {signature} == check_signature {check_signature}')
            return True


class PayooNotify(BasePaymentMultiVN):
    _tweak = payment_portal.PayooTweak
    _method = settings.PAYOO_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from payoo portal
        :return:
        """
        country = get_ip(request)
        # page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)

        order_no = request.GET.get('order_no', '')
        if order_no == '':
            logger.warning('Thankyou payoo is missing order_no')
            return render(request, fail_template,
                          {"error_message": "Order can not be created. Please try again"})
        transaction_status = request.GET.get('status', '')
        total_amount = request.GET.get('totalAmount', '')

        if transaction_status == '1':
            try:
                crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                    self._tweak.get_user_info_v2(order_no)
                encrypt_order_email_md5(order_no, self._tweak)
                return self._render(request, order_no, discount_code, total_amount, crm_id, self._method.lower(),
                                c_email=payer_email, c_phone=phone, is_upgrade=is_upgrade, membership=membership)
            except:
                return self._render_without_voucher(request)
        else:
            error_msg = "Your payment did not go through"
            if request.GET.get('errormsg'):
                error_msg = request.GET.get('errormsg')
            return render(request, fail_template,
                          {"error_message": f"{error_msg}. Please try again"})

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
                    if k == 'order_description':
                        v = urllib.parse.unquote_plus(v)
                    strData += '|%s' % v
            except Exception as e:
                strData = ''
            return strData

    def post(self, request):
        device = get_device(request)
        logger.info("/notify_payoo: POST {}".format(dict(request.POST.dict())))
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
                    # crm_id, session = payment_portal.PayooTweak.get_crm_id_and_session(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['order_cash_amount']
                    # session = PaymentNotification.get('session', session)
                    customer_name = PaymentNotification.get('customer', {}).get('name', '')
                else:  # pay at store
                    PaymentNotification = data['PaymentNotification']

                    order_no = PaymentNotification['OrderNo']
                    # crm_id, session = payment_portal.PayooTweak.get_crm_id_and_session(order_no)
                    transaction_status = data['PaymentNotification']['State']
                    total_amount = PaymentNotification['OrderCashAmount']
                    customer_name = ''
            except Exception as e:
                logger.exception("/notify_payoo: Get PaymentNotification from {}".format(data))
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

            # dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)
            #
            # payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()
            #
            # if payoo_checksum.upper() != signature:
            #     logger.warning(f"/notify_payoo: Invalid signature {payoo_checksum.upper()}, correct is {signature}")
            #     if data['PaymentNotification'].get('PaymentMethod') == 'QRCODE':
            #         return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            #     return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})

            check = None
            try:
                order_ship_date = PaymentNotification.get('order_ship_date',
                                                          covert_time_delta(0, 0).strftime('%d/%m/%Y')).split('/')
                order_ship_date.reverse()
                check = check_payoo_order(order_no, ''.join(order_ship_date))
                if json.loads(check[1]['ResponseData'])['ResponseCode'] not in (0, 2, 4):
                    raise ValueError(f"ResponseCode {json.loads(check[1]['ResponseData'])['ResponseCode']}")
                    # return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            except:
                logger.exception(f'check payoo order fail {check}')
                dataHash = self.make_payoo_hash(data['PaymentNotification'], keyFields)

                payoo_checksum = hashlib.sha512(dataHash.encode()).hexdigest()

                if payoo_checksum.upper() != signature:
                    logger.warning(f"/notify_payoo: Invalid signature {payoo_checksum.upper()}, correct is {signature}")
                    if data['PaymentNotification'].get('PaymentMethod') == 'QRCODE':
                        return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
                    return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})
            try:
                logger.info(f'FAMILY PLAN: check_voucher_created {order_no}')
                voucher_created = voucher_util.check_voucher_created(order_no)
                logger.info(f'FAMILY PLAN: voucher_created {voucher_created}')
            except Exception as e:
                logger.exception("/notify_payoo: check_voucher_created {}".format(order_no))
                voucher_created = False

            if transaction_status == 'PAYMENT_RECEIVED':
                if not voucher_created:
                    quantity = 1
                    device = ''
                    method = self._method
                    currency = self._default_currency
                    vnd_amount = total_amount
                    # crm_id, session = self._tweak.get_crm_id_and_session(order_no)
                    # membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                    #     self._tweak.break_info(session)
                    crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                        self._tweak.get_user_info_v2(order_no)
                    if not discount_code:
                        discount_code = 'VNTEL'
                    customer_email = payer_email
                    customer_name = name
                    payment_info = {
                        'data': {'data': data, 'keyFields': keyFields, 'signature': signature},
                        'data_order': self._tweak.get_data(order_no),
                    }
                    if is_upgrade:
                        voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, self._country_code, customer_email, phone, lead_source, discount_code, membership, quantity, vnd_amount, currency.lower(), device, method, payment_info)
                        logger.warning(f"Handle after success_payment_upgrade: {voucher_list}")
                    else:
                        voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                            customer_email, phone,
                                                            lead_source, discount_code, price_reducing_code, membership,
                                                            quantity,
                                                            vnd_amount, currency.lower(),
                                                            device, method, payment_info, check_voucher_created=False)
                voucher_created = True
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
            else:
                logger.warning("/notify_payoo: Invalid signature")
                return render(request, 'pages/payoo.html', {'error_message': 'Invalid signature'})  # Payoo will retry
                # return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
        except:
            logger.exception("/notify_payoo: POST {}".format(dict(request.POST)))  # Payoo will retry, slack will log
            raise
            # return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})

    def gen_voucher_for_new_case(self, order_no, crm_id, membership, quantity, discount_percent, discount_code,
                                 total_amount, vnd_amount, price_reducing_code, lead_source,
                                 customer_name, phone, customer_email, device="!iPhone",
                                 data_type="LEAD", data=None, signature='', keyFields=''):
        payment_info = {
            'data': {'data': data or {}, 'keyFields': keyFields,
                     'signature': signature},
            'data_order': self._tweak.get_data(order_no),
        }
        method = self._method
        currency = self._default_currency
        voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                            customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership,
                                            quantity,
                                            vnd_amount, currency.lower(),
                                            device, method, payment_info, check_voucher_created=False)

        return voucher_list


class ShopeeNotify(BasePaymentMultiVN):
    _tweak = ShopeeTweak
    _method = settings.SHOPEE_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'
    _check_ip = True
    _check_signature = True

    def get(self, request):
        """
        Wait for voucher being created and show customer
        return_url?amount=1000&client_id=11000193&reference_id=Test_returnURL_015&result_code=204 &signature=LZJKgra6apb8-wNJE7pDEVNbiVfq5uzhfk41YJJLr1E%3D
        """
        # country = get_ip(request)
        country = self._country_code
        # page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        result_code = request.GET.get('result_code', '')
        amount = int(float(request.GET.get('amount', 0))) / 100
        order_id = request.GET.get('reference_id', '')
        transaction_sn = request.GET.get('transaction_sn', '')
        client_id = request.GET.get('client_id', '')
        signature = request.GET.get('signature', '')
        if result_code == 201:
            return render(request, fail_template,
                          {"error_message": "Thanh toán đã bị huỷ, vui lòng thực hiện lại."})
        elif result_code == 202:
            return render(request, fail_template,
                          {"error_message": "Thanh toán không thành công, vui lòng thực hiện lại."})
        elif result_code == 204:
            return render(request, fail_template,
                          {"error_message": "Hết hạn thanh toán, vui lòng thực hiện lại."})

        key = settings.SHOPEE_SECRET_KEY_WEB if client_id == settings.SHOPEE_CLIENT_ID_WEB \
            else settings.SHOPEE_SECRET_KEY_APP
        data = request.META['QUERY_STRING'].split('&signature')
        data_rest = data[-1].split('&', 1)
        if len(data_rest) > 1:
            data = f'{data[0]}&{data_rest[-1]}'
        else:
            data = data[0]
        # check_signature = generate_redirect_shopee_signature(data, key)
        # if parse.unquote(signature) != check_signature:
        #     return render(request, fail_template,
        #                   {"error_message": "Thanh toán không thể xác thực, vui lòng thực hiện lại."})
        try:
            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                self._tweak.get_user_info_v2(order_id)
            encrypt_order_email_md5(order_id, self._tweak)
            return self._render(request, order_id, discount_code, amount, crm_id, self._method.lower(),
                                c_email=payer_email, c_phone=phone, is_upgrade=is_upgrade, membership=membership)
        except:
            return self._render_without_voucher(request)

    def process(self, request, data):
        data_post = json.loads(data)
        logger.info(f'Header {request.META} {data_post}')
        device = get_device(request)
        logger.debug("device: ", device)

        # country = get_ip(request)
        if self._check_ip:
            ip = request.META.get("HTTP_CF_CONNECTING_IP")
            if settings.ELSA_STAGE == 'production' and ip not in settings.SHOPEE_IPS:
                _is_admin = False
                try:
                    _is_admin = ip in AdminIp.get_all()
                except:
                    logger.exception('check _is_admin ip')
                if not _is_admin:
                    logger.warning(f'Shopee Post :: IP not in range')
                    return HttpResponse(json.dumps({
                        "errcode": 1,
                        "debug_msg": 'IP not in range',
                    }), content_type='application/json')
        order_no = data_post.get('reference_id')
        client_id = request.META.get("HTTP_X_AIRPAY_CLIENTID")
        signature = request.META.get("HTTP_X_AIRPAY_REQ_H")
        key = settings.SHOPEE_SECRET_KEY_WEB if client_id == settings.SHOPEE_CLIENT_ID_WEB \
            else settings.SHOPEE_SECRET_KEY_APP

        if self._check_signature:
            check_signature = generate_shopee_signature_check(data, key)

            if signature != check_signature:
                logger.warning(
                    f'Shopee Post :: signature {signature} != check_signature {check_signature}')
                return HttpResponse(json.dumps({
                    "errcode": 2,
                    "debug_msg": 'Signature not match',
                }), content_type='application/json')

        try:
            # voucher_created = self.check_voucher_created(order_no)
            voucher_list = voucher_util.get_voucher_list(order_no)
        except Exception as e:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False
        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method
            currency = self._default_currency
            vnd_amount = int(data_post.get('amount')) / 100
            # amount = self.convert_to_usd(vnd_amount, 'vnd')
            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                self._tweak.get_user_info_v2(order_no)
            if not discount_code:
                discount_code = 'VNTEL'
            customer_email = payer_email
            customer_name = name
            payment_info = {
                'data': data_post,
                'data_order': self._tweak.get_data(order_no),
            }
            if is_upgrade:
                voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, self._country_code, customer_email, phone, lead_source, discount_code, membership, quantity, vnd_amount, currency.lower(), device, method, payment_info)
            else:
                voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                    customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership,
                                                    quantity,
                                                    vnd_amount, currency.lower(),
                                                    device, method, payment_info, check_voucher_created=False)
            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'success',
            }), content_type='application/json')
        else:
            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'success',
            }), content_type='application/json')

    def post(self, request):
        try:
            return self.process(request, request.body)
        except:
            logger.exception(f'Shoppe Post :: {dict(request.POST.dict())} {request.body}')


class VNPayReturn(BasePaymentMultiVN):
    _tweak = VNPayTweak
    _method = settings.VNPAY_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'
    # TODO: some dynamic settings to avoid checking when rerun
    _check_ip = False
    _check_signature = True

    def get(self, request):
        country = self._country_code
        fail_template = self.get_fail_template(country)
        input_data = request.GET
        if input_data:
            vnp = VNPAY()
            vnp.responseData = input_data.dict()
            order_id = input_data['vnp_TxnRef']
            amount = int(input_data['vnp_Amount']) / 100
            # order_desc = input_data['vnp_OrderInfo']
            vnp_transaction_no = input_data['vnp_TransactionNo']
            vnp_response_code = input_data['vnp_ResponseCode']
            # vnp_TmnCode = input_data['vnp_TmnCode']
            # vnp_PayDate = input_data['vnp_PayDate']
            # vnp_BankCode = input_data['vnp_BankCode']
            # vnp_CardType = input_data['vnp_CardType']
            if vnp.validate_response(settings.VNPAY_HASH_SECRET_KEY):
                if vnp_response_code == "00":
                    crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                        self._tweak.get_user_info_v2(order_id)
                    return self._render(request, order_id, discount_code, amount, crm_id, self._method.lower(),
                                        c_email=payer_email, c_phone=phone, is_upgrade=is_upgrade, membership=membership)
                else:
                    logger.warning(f'VNPay return {input_data}')
                    return render(request, fail_template,
                                  {"error_message": f"Thanh toán không thể xác thực, vui lòng thực hiện lại. "
                                                    f"Mã giao dịch {vnp_transaction_no}. Mã lỗi: {vnp_response_code}."})
            else:
                logger.warning(f'VNPay return {input_data}')
                return render(request, fail_template,
                              {"error_message": f"Thanh toán không thể xác thực, vui lòng thực hiện lại. "
                                                f"Mã giao dịch {vnp_transaction_no}. Mã lỗi: Sai checksum."})
        else:
            logger.warning(f'VNPay return {input_data}')
            return render(request, fail_template,
                          {"error_message": "Không rõ kết quả hanh toán, vui lòng thực hiện lại."})


class VNPayNotify(BasePaymentMultiVN):
    _tweak = VNPayTweak
    _method = settings.VNPAY_METHOD
    _country_code = 'VN'
    _default_currency = 'VND'
    _check_ip = False
    _check_signature = True

    def get(self, request):
        try:
            return self.process_check(request, request.GET.dict())
        except:
            logger.exception(f'VNPayNotify :: {dict(request.GET.dict())}')
            return JsonResponse({'RspCode': '00', 'Message': 'Confirm Success'})

    def process_check(self, request, data):
        # logger.info(f'Header {request.META} {data}')
        # device = get_device(request)

        if data:
            vnp = VNPAY()
            vnp.responseData = data
            order_no = data['vnp_TxnRef']
            amount = data['vnp_Amount']
            order_desc = data['vnp_OrderInfo']
            vnp_TransactionNo = data['vnp_TransactionNo']
            vnp_ResponseCode = data['vnp_ResponseCode']
            # vnp_TmnCode = data['vnp_TmnCode']
            # vnp_PayDate = data['vnp_PayDate']
            # vnp_BankCode = data['vnp_BankCode']
            # vnp_CardType = data['vnp_CardType']
            if vnp.validate_response(settings.VNPAY_HASH_SECRET_KEY):
                # Check & Update Order Status in your Database
                try:
                    # voucher_created = self.check_voucher_created(order_no)
                    voucher_list = voucher_util.get_voucher_list(order_no)
                except Exception as e:
                    logger.exception(f"No voucher created for: {order_no}. Will create new one.")
                    voucher_list = False
                firstTimeUpdate = not voucher_list
                totalAmount = amount
                if totalAmount:
                    if firstTimeUpdate:
                        if vnp_ResponseCode == '00':
                            # Payment Success.
                            self.process_success_case(data)
                        else:
                            logger.warning(f'VNPay: Payment Error {data}')

                        # Return VNPAY: Merchant update success
                        result = JsonResponse({'RspCode': '00', 'Message': 'Confirm Success'})
                    else:
                        # Already Update
                        result = JsonResponse({'RspCode': '02', 'Message': 'Order Already Update'})
                else:
                    # invalid amount
                    result = JsonResponse({'RspCode': '04', 'Message': 'invalid amount'})
            else:
                # Invalid Signature
                result = JsonResponse({'RspCode': '97', 'Message': 'Invalid Signature'})
        else:
            result = JsonResponse({'RspCode': '99', 'Message': 'Invalid request'})

        return result

    def process_success_case(self, data):
        quantity = 1
        device = ''
        method = self._method
        currency = self._default_currency
        order_no = data['vnp_TxnRef']
        amount = data['vnp_Amount']
        vnd_amount = int(amount) / 100
        # amount = self.convert_to_usd(vnd_amount, 'vnd')
        crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
            self._tweak.get_user_info_v2(order_no)
        if not discount_code:
            discount_code = 'VNTEL'
        customer_email = payer_email
        customer_name = name
        payment_info = {
            'data': data,
            'data_order': self._tweak.get_data(order_no),
        }
        voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                            customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership,
                                            quantity,
                                            vnd_amount, currency.lower(),
                                            device, method, payment_info, check_voucher_created=False)

        return voucher_list


class My2C2PReturn(BasePaymentMultiVN):
    _tweak = My2C2PVietnamTweak
    _method = settings.MY2C2P_VIETNAM_METHOD
    _merchant = settings.MY2C2P_VIETNAM_MERCHANT_ID
    _secret = settings.MY2C2P_VIETNAM_SECRET
    _default_discount_code = 'THTEL'
    _country_code = 'TH'
    _default_currency = 'THB'
    _agent = ''
    _currency_key = 'currencyCode'
    _amount_key = 'amount'
    _order_no_key = 'invoiceNo'
    _merchant_key = 'merchantID'
    _country_key = ''
    _status_key = 'respCode'
    _expected_status = ["0000"]
    payment_error_timeout_msg = "ขออภัย ระบบต้องใช้เวลาในการดำเนินงาน. กรุณาติดต่อแผนกดูแลลูกค้าเพื่อได้รับความช่วยเหลือ"
    # BE payment response
    # {
    #     "merchantID": "JT04",
    #     "invoiceNo": "280520075921",
    #     "cardNo": "411111XXXXXX1111",
    #     "amount": "230.87",
    #     "currencyCode": "THB",
    #     "tranRef": "2868821",
    #     "referenceNo": "2785703",
    #     "approvalCode": "531484",
    #     "eci": "05",
    #     "transactionDateTime": "20200528080508",
    #     "respCode": "0000",
    #     "respDesc": "Success"
    # }
    # FE payment response
    # {
    #     "invoiceNo": "280520075921",
    #     "channelCode": "CC",
    #     "respCode": "2000",
    #     "respDesc": "Transaction is completed, please do payment inquiry request for full payment information."
    # }

    def post(self, request):
        res = json.loads(base64.b64decode(request.POST.get('paymentResponse')))
        order_id = res.get(self._order_no_key)
        status = res.get('respCode')
        if order_id and status == '2000':
            try:
                data = self._tweak.get_data(order_id)
                encrypt_order_email_md5(order_id, self._tweak)
                return self._render(request, order_id, data['discount_code'],
                                    data['actual_amount'], data['crm_id'], self._method.lower(),
                                    c_email=data['email'], c_phone=data['phone'], country=self._country_code, is_upgrade=data.get('is_upgrade', False), membership=data['membership'])
            except:
                return self._render_without_voucher(request)
        else:
            # country = get_ip(request)
            country = self._country_code
            fail_template = self.get_fail_template(country)
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})


class My2C2PNotify(My2C2PReturn):
    def verify_data(self, data_post):
        # TODO: write verify function
        return True

    def process(self, request, data_post, is_rerun=False):
        # country = get_ip(request)
        order_no = data_post[self._order_no_key]
        if not self.verify_data(data_post):
            logger.warning(f'{self._method} :: verify data {data_post}')
            return HttpResponse(json.dumps({
                "errcode": 1,
                "debug_msg": 'data need to be checked',
            }), content_type='application/json')

        if self._agent:
            agent = request.META.get("HTTP_USER_AGENT")
            if settings.ELSA_STAGE == 'production' and agent != self._agent:
                logger.warning(f'{self._method} :: Agent need to check {agent} {data_post}')
                return HttpResponse(json.dumps({
                    "errcode": 1,
                    "debug_msg": '`Agent` need to be checked',
                }), content_type='application/json')

        if data_post[self._status_key] not in self._expected_status:
            # TODO: save to check
            try:
                data_order = self._tweak.get_data(order_no)
                HandlePaymentFailCases.saving_payment_fail_case(self, tx=order_no, method=self._method, email=data_order.get('email'), message=data_post.get('respDesc'), payment_data={
                        "error_details": {
                            "issue": data_post[self._status_key],
                            "description": data_post.get("respDesc"),
                            "message": data_post.get("respDesc")
                        },
                        "phone": data_order.get("phone"),
                        "email": data_order.get("email"),
                        "discount_code": data_order.get("discount_code"),
                        **data_post})
            except Exception as e:
                logger.error(str(e))
                pass

            logger.warning(f'{self._method} check {self._status_key}: {data_post}')
            return HttpResponse(json.dumps({
                "errcode": 1,
                "debug_msg": f'`{self._status_key}` need to be checked',
            }), content_type='application/json')

        if data_post[self._merchant_key] != self._merchant:
            # TODO: save to check
            logger.warning(f'{self._method} check {self._merchant_key}: {data_post}')
            return HttpResponse(json.dumps({
                "errcode": 1,
                "debug_msg": f'`{self._merchant_key}` need to checked',
            }), content_type='application/json')

        # signature = data_post.get('custom')
        # if not self.is_signature_matched():
        #     # TODO: save to check
        #     logger.warning(f'paypal vietnam check signature: {data_post}')
        #     return HttpResponse(json.dumps({
        #         "errcode": 1,
        #         "debug_msg": '`signature` need to checked',
        #     }), content_type='application/json')


        try:
            # voucher_created = self.check_voucher_created(order_no)
            voucher_list = voucher_util.get_voucher_list(order_no)
            logger.warning(f"{self._method} - order no: {order_no} pass validation. Data: {data_post}. Voucher info: {voucher_list}")
        except Exception as e:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False
        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method
            currency = data_post.get(self._currency_key)
            amount = float(data_post.get(self._amount_key))

            payment_info = {
                'data': data_post,
                'data_order': self._tweak.get_data(order_no),
            }
            if currency.lower() != payment_info['data_order']['currency'].lower() \
                    or amount < int(float(payment_info['data_order']['actual_amount'])):
                # TODO: save to check
                logger.warning(f'paypal vietnam check money: {data_post}')
                return HttpResponse(json.dumps({
                    "errcode": 1,
                    "debug_msg": '`money` need to checked',
                }), content_type='application/json')

            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                payment_info['data_order']['crm_id'], payment_info['data_order']['membership'], \
                payment_info['data_order']['phone'], payment_info['data_order']['email'], \
                payment_info['data_order']['discount_code'], payment_info['data_order']['price_reducing_code'], \
                payment_info['data_order']['data_type'], payment_info['data_order']['name'], \
                payment_info['data_order']['lead_source'], payment_info['data_order'].get('is_upgrade', False)
            if not discount_code:
                discount_code = self._default_discount_code
            customer_email = payer_email
            customer_name = name
            if self._country_key:
                customer_country = data_post.get(self._country_key, self._country_code)
            else:
                customer_country = self._country_code
            if is_rerun:
                is_upgrade = False
            if is_upgrade:
                voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, customer_country, customer_email, phone, lead_source, discount_code, membership, quantity, amount, self._default_currency.lower(), device, method, payment_info)
            else:
                voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, customer_country,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                amount, self._default_currency.lower(),
                                                device, method, payment_info, check_voucher_created=False)

            if is_rerun:
                try:
                    HandlePaymentFailCases.update_status(self, tx=order_no, message=data_post.get('respDesc'))
                except Exception as e:
                    logger.error('could not update fail case')
                    pass

            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'Payment ran successfully',
            }), content_type='application/json')
        else:
            return HttpResponse(json.dumps({
                "errcode": 0,
                "debug_msg": 'success',
            }), content_type='application/json')

    def post(self, request):
        try:
            res = json.loads(request.body)
            return self.process(request,  jwt.decode(res['payload'], self._secret, algorithms=["HS256"]))
        except:
            logger.exception(f'{self._method} Post :: {dict(request.POST.dict())} {request.body}')
            return HttpResponse(json.dumps({
                "errcode": 1,
                "debug_msg": 'exception',
            }), content_type='application/json')


class My2C2PReturnID(My2C2PReturn):
    _tweak = My2C2PIndoTweak
    _method = settings.MY2C2P_INDO_METHOD
    _merchant = settings.MY2C2P_INDO_MERCHANT_ID
    _secret = settings.MY2C2P_INDO_SECRET
    _default_discount_code = 'IDTEL'
    _country_code = 'ID'
    _default_currency = 'IDR'
    _agent = ''
    _currency_key = 'currencyCode'
    _amount_key = 'amount'
    _order_no_key = 'invoiceNo'
    _merchant_key = 'merchantID'
    _country_key = ''
    _status_key = 'respCode'
    _expected_status = ["0000"]
    payment_error_timeout_msg = "Maaf, sistem terlalu lama untuk diproses, silakan hubungi pihak layanan pelanggan untuk mendapatkan bantuan!"


class My2C2PNotifyID(My2C2PNotify):
    _tweak = My2C2PIndoTweak
    _method = settings.MY2C2P_INDO_METHOD
    _merchant = settings.MY2C2P_INDO_MERCHANT_ID
    _secret = settings.MY2C2P_INDO_SECRET
    _default_discount_code = 'IDTEL'
    _country_code = 'ID'
    _default_currency = 'IDR'
    _agent = ''
    _currency_key = 'currencyCode'
    _amount_key = 'amount'
    _order_no_key = 'invoiceNo'
    _merchant_key = 'merchantID'
    _country_key = ''
    _status_key = 'respCode'
    _expected_status = ["0000"]


class PaypalVietnamReturn(BasePaymentMultiVN):
    _tweak = PaypalVietnamTweak
    _method = settings.PAYPAL_VIETNAM_METHOD
    _country_code = 'TH'
    _default_currency = 'THB'
    _default_discount_code = 'THTEL'
    _currency_key = 'currency_code'
    _amount_key = 'value'
    _order_no_key = 'order_no'
    _status_key = 'status'
    _expected_status = ["COMPLETED"]
    _thank_you_slug = 'vietnam-paypal'
    _paypal_account = 'SEA'

    def get(self, request):
        order_id = request.GET.get(self._order_no_key)
        country = self._country_code
        fail_template = self.get_fail_template(country)

        if order_id:
            data = self._tweak.get_data(order_id)
            if data:
                encrypt_order_email_md5(order_id, self._tweak)
                currency = data.get('currency', self._default_currency)
                if currency.lower() == 'mxn':
                    self._country_code = 'MX'
                return self._render(request, order_id, data['discount_code'],
                                data['actual_amount'], data['crm_id'], self._method.lower(),
                                c_email=data['email'], c_phone=data['phone'], c_name=data['name'], country=self._country_code, is_upgrade=data['is_upgrade'], membership=data['membership'])
            else:
                return self._render_without_voucher(request)
        payer_id = request.GET.get('PayerID')
        if payer_id:
            return self._render_without_voucher(request)
        return render(request, fail_template, {"error_message": "Your payment did not go through. Please try again"})

    def process(self, request, data_post, form_data, is_rerun=False):
        error_detail = data_post.get("details")[0] if data_post.get("details") else None
        if error_detail:
            if error_detail.get("issue") == "INSTRUMENT_DECLINED":
                try:
                    HandlePaymentFailCases.saving_payment_fail_case(self, tx=form_data.get('order_id'), method=self._method, email=form_data.get("email", "pm@elsanow.io"), message=error_detail.get("issue"), payment_data={
                        "error_details": {
                            "issue": error_detail.get("issue"),
                            "description": error_detail.get("description"),
                            "message": data_post.get("message")
                        },
                        **form_data})
                except Exception as e:
                    logger.error(str(e))
                return {}
            elif error_detail:
                logger.warning(f"{error_detail.get('description')} {data_post.get('debug_id')} {form_data.get('order_id')}")
                return {}
            elif data_post.get("purchase_units", None) is None:
                logger.warning(f"The order information is invalid. {data_post}")
                return {}

        _status = data_post.get(self._status_key, "")
        if _status == "PENDING":
            logger.warning(f"Paypal pending reason: {data_post.get('status_details', {})}")
            return {}
        if _status != self._expected_status[0]:
            logger.warning(f'Status is not accepted: {_status}')
            return {}

        order_capture = data_post["purchase_units"][0]["payments"]["captures"][0]
        order_no = order_capture["invoice_id"]

        try:
            voucher_list = voucher_util.get_voucher_list(order_no)
        except Exception as e:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False
        if not voucher_list:
            try:
                quantity = 1
                device = ''
                method = self._method
                currency = order_capture["amount"].get(self._currency_key)
                self._default_currency = currency
                amount = float(order_capture["amount"].get(self._amount_key))

                payment_info = {
                    'data': data_post,
                    'data_order': self._tweak.get_data(order_no),
                }
                if currency.lower() != payment_info['data_order']['currency'].lower() \
                        or amount < int(float(payment_info['data_order']['actual_amount'])):
                    # TODO: save to check
                    logger.warning(f'PayPal SEA need to check currency/amount: {data_post}')
                    return {}

                crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                    payment_info['data_order']['crm_id'], payment_info['data_order']['membership'], \
                    payment_info['data_order']['phone'], payment_info['data_order']['email'], \
                    payment_info['data_order']['discount_code'], payment_info['data_order']['price_reducing_code'], \
                    payment_info['data_order']['data_type'], payment_info['data_order']['name'], \
                    payment_info['data_order']['lead_source'], payment_info['data_order'].get('is_upgrade', False)
                if not discount_code:
                    discount_code = self._default_discount_code
                customer_email = payer_email
                customer_name = name
                customer_country = self._country_code
                if currency in ['MXN']:
                    customer_country = 'MX'
                if is_rerun:
                    is_upgrade = False
                if is_upgrade:
                    voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, customer_country, customer_email, phone, lead_source, discount_code, membership, quantity, amount, self._default_currency.lower(), device, method, payment_info)
                else:
                    voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, customer_country,
                                                    customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership,
                                                    quantity,
                                                    amount, self._default_currency.lower(),
                                                    device, method, payment_info, check_voucher_created=False)
            except Exception as e:
                raise e

        return {"return_url": f"{settings.DOMAIN}/payment/thank-you/{self._thank_you_slug}?order_no={order_no}"}

    def post(self, request):
        data_request = request.POST.dict() or json.loads(request.body)
        try:
            account = getattr(self, '_paypal_account', 'SEA')
            logger.info(f'PayPal-Vietnam capture order_id: {data_request.get("order_id")}')
            response = payment_portal.paypal_capture_order(data_request.get("order_id"), account=account)
            extend_obj = self.process(request, response, data_request)
            response.update(extend_obj)
            logger.info(f"Paypal-Vietnam capture result: {response}")
            return JsonResponse(data=response)
        except Exception as e:
            logger.exception(f'{self._method} Post :: {data_request}')
            return HttpResponse(content=str(e), status=400)

class PaypalTaiwanReturn(PaypalVietnamReturn):
    _tweak = PaypalTaiwanTweak
    _country_code = 'TW'
    _default_currency = 'TWD'
    _default_discount_code = 'TWTELTW'
    _thank_you_slug = 'paypal-tw'

class PaypalIndoReturn(PaypalVietnamReturn):
    _tweak = PaypalIndoTweak
    _country_code = 'ID'
    _default_currency = 'USD'
    _default_discount_code = 'IDTEL'
    _thank_you_slug = 'paypal-indo'

class PaypalPhilippinesReturn(PaypalVietnamReturn):
    _tweak = PaypalSeaTweak
    _country_code = 'PH'
    _default_currency = 'PHP'
    _default_discount_code = 'PHTELPH'
    _thank_you_slug = 'paypal-ph'

class PaypalSingaporeReturn(PaypalVietnamReturn):
    _tweak = PaypalSeaTweak
    _country_code = 'SG'
    _default_currency = 'SGD'
    _default_discount_code = 'SGTELSG'
    _thank_you_slug = 'paypal-sg'

class PaypalMalaysiaReturn(PaypalVietnamReturn):
    _tweak = PaypalSeaTweak
    _country_code = 'MY'
    _default_currency = 'USD'
    _default_discount_code = 'MYTELMY'
    _thank_you_slug = 'paypal-my'

class PaypalJapanReturn(PaypalVietnamReturn):
    _tweak = PaypalJapanTweak
    _country_code = 'JP'
    _default_currency = 'JPY'
    _default_discount_code = 'JPTELJP'
    _thank_you_slug = 'paypal-jp'

class PaypalUSReturn(PaypalVietnamReturn):
    _tweak = PaypalUSTweak
    _method = 'paypal-global'
    _country_code = 'US'
    _paypal_account = 'US'
    _default_currency = 'USD'
    _default_discount_code = 'USTELUS'
    _thank_you_slug = 'paypal-us'

class PaypalHongkongReturn(PaypalVietnamReturn):
    _tweak = PaypalHongkongTweak
    _country_code = 'HK'
    _default_currency = 'HKD'
    _default_discount_code = 'HKTELHK'
    _thank_you_slug = 'paypal-hk'

class PaypalBrazilReturn(PaypalVietnamReturn):
    _tweak = PaypalBrazilTweak
    _country_code = 'BR'
    _default_currency = 'BRL'
    _default_discount_code = 'BRTELBR'
    _thank_you_slug = 'paypal-br'

class AfteeTaiwanReturn(BasePaymentMultiVN):
    _tweak = AfteeTaiwanTweak
    _method = settings.AFTEE_TAIWAN_METHOD
    _country_code = 'TW'
    _default_currency = 'TWD'
    _default_discount_code = 'TWTELTW'

    def get(self, request):
        order_id = request.GET.get('order_no')
        country = self._country_code
        fail_template = self.get_fail_template(country)

        if order_id:
            data = self._tweak.get_data(order_id)
            if data:
                encrypt_order_email_md5(order_id, self._tweak)
                return self._render(request, order_id, data['discount_code'],
                                data['actual_amount'], data['crm_id'], self._method.lower(),
                                c_email=data['email'], c_phone=data['phone'], country=self._country_code, is_upgrade=data['is_upgrade'], membership=data['membership'])

        return render(request, fail_template, {"error_message": "Your payment did not go through. Please try again"})

    def process_payment_success(self, request, data_post, is_rerun=False):
        order_no = data_post.get('shop_transaction_no')
        if not order_no:
            logger.warning(f'{self._method} :: order_id not found in data_post: {data_post}')
            return ['order_id not found in data_post!']

        if data_post.get('authorization_result') != 1 or data_post.get('authorization_result_ng_reason') is not None:
            logger.warning(f"{self._method} :: authorization_result is not successful: {data_post.get('authorization_result_ng_reason')}")
            return ['authorization_result is not successful!']

        try:
            voucher_list = voucher_util.get_voucher_list(order_no)
        except Exception as e:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False
        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method
            amount = data_post.get('amount')

            customer = data_post.get('customer', {})

            payment_info = {
                'data': data_post,
                'data_order': self._tweak.get_data(order_no),
            }
            if not payment_info['data_order']:
                logger.warning(f'{self._method} :: data_order not found for order_no: {order_no}')
                return ['data_order not found!']

            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                payment_info['data_order']['crm_id'], payment_info['data_order']['membership'], \
                payment_info['data_order']['phone'], payment_info['data_order']['email'], \
                payment_info['data_order']['discount_code'], payment_info['data_order']['price_reducing_code'], \
                payment_info['data_order']['data_type'], payment_info['data_order']['name'], \
                payment_info['data_order']['lead_source'], payment_info['data_order'].get('is_upgrade', False)
            if not discount_code:
                discount_code = self._default_discount_code
            if is_rerun:
                is_upgrade = False
            customer_email = payer_email
            if customer.get('email') != payer_email:
                customer_email = customer.get("email")

            customer_name = name
            customer_country = self._country_code
            if is_upgrade:
                voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, customer_country, customer_email, phone, lead_source, discount_code, membership, quantity, amount, self._default_currency.lower(), device, method, payment_info)
            else:
                voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, customer_country,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                amount, self._default_currency.lower(),
                                                device, method, payment_info, check_voucher_created=False, is_rerun=is_rerun)
        return voucher_list

    def post(self, request):
        try:
            try:
                data_request = json.loads(request.body.decode('utf-8'))
            except Exception:
                data_request = request.POST.dict()
            logger.info(f'Aftee notify info: {data_request}')
            result = self.process_payment_success(request, data_request)

            return HttpResponse(content=",".join(
                x.decode() if isinstance(x, bytes) else str(x) for x in result
            ), status=200)
        except Exception as e:
            logger.exception(f'{self._method} Post :: {data_request}')
            return HttpResponse(content=str(e), status=400)

class PagSeguroReturn(BasePaymentMultiVN):
    _tweak = PagSeguroTweak
    _method = settings.PAGSEGURO_METHOD
    _country_code = 'BR'
    _default_currency = 'BRL'
    _default_discount_code = 'BRTELBR'
    _status = 'COMPLETE'

    def get(self, request):
        order_id = request.GET.get('order_no')
        country = self._country_code
        fail_template = self.get_fail_template(country)

        if order_id:
            data = self._tweak.get_data(order_id)
            if data:
                encrypt_order_email_md5(order_id, self._tweak)
                return self._render(request, order_id, data['discount_code'],
                                data['actual_amount'], data['crm_id'], self._method.lower(),
                                c_email=data['email'], c_phone=data['phone'], country=self._country_code, is_upgrade=data['is_upgrade'], membership=data['membership'])
        return render(request, fail_template, {"error_message": "Your payment did not go through. Please try again"})

    def post(self, request):
        data_post = request.POST.dict() or json.loads(request.body)
        logger.info(f'PagSeguro notify info: {data_post}')

        transaction_code = data_post.get('transaction_code')
        transaction_data = self.get_transaction(transaction_code)
        logger.info(f'PagSeguro get transaction {transaction_code}: {transaction_data}')
        if transaction_data:
            transaction_status = transaction_data.get('status')
            if transaction_status != self._status:
                logger.warning(f"PagSeguro transaction is not completed. {transaction_data}")
                if transaction_status == 'REFUNDED':
                    # Handle refund
                    logger.info(f"Refunded order {transaction_code}")
                    pass
                return HttpResponse(content=f"PagSeguro transaction is not completed.", status=400)

            currency = transaction_data['order']['currency']
            self._default_currency = currency

            order_no = transaction_data['integration']['reference']
            order_items = transaction_data['order']['items']

            try:
                voucher_list = voucher_util.get_voucher_list(order_no)
            except Exception as e:
                logger.exception(f"No voucher created for: {order_no}. Will create new one.")
                voucher_list = False
            if not voucher_list:
                quantity = 1
                device = ''
                method = self._method
                total_amount = sum([i['unit_price'] * i['quantity'] for i in order_items])

                payment_info = {
                    'data': data_post,
                    'data_order': self._tweak.get_data(order_no),
                }

                crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source, is_upgrade = \
                    payment_info['data_order']['crm_id'], payment_info['data_order']['membership'], \
                    payment_info['data_order']['phone'], payment_info['data_order']['email'], \
                    payment_info['data_order']['discount_code'], payment_info['data_order']['price_reducing_code'], \
                    payment_info['data_order']['data_type'], payment_info['data_order']['name'], \
                    payment_info['data_order']['lead_source'], payment_info['data_order'].get('is_upgrade', False)
                if not discount_code:
                    discount_code = self._default_discount_code

                customer_email = payer_email
                customer_name = name
                customer_country = self._country_code
                if is_upgrade:
                    voucher_list = self.success_payment_upgrade(order_no, crm_id, data_type, customer_name, customer_country, customer_email, phone, lead_source, discount_code, membership, quantity, total_amount, self._default_currency.lower(), device, method, payment_info)
                else:
                    voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, customer_country,
                                                    customer_email, phone,
                                                    lead_source, discount_code, price_reducing_code, membership,
                                                    quantity,
                                                    total_amount, self._default_currency.lower(),
                                                    device, method, payment_info, check_voucher_created=False)

        return HttpResponse(content=transaction_data)

    def get_transaction(self, transction_code):
        try:
            credentials = f"{settings.PAGSEGURO_SHOP_ID}:{settings.PAGSEGURO_SECRET_KEY}"
            auth_encoded = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
            headers = {
                "accept": "application/vnd.boacompra.com.v1+json; charset=UTF-8",
                "content-type": "application/json",
                "authorization": f"Basic {auth_encoded}"
            }
            url = f"{settings.PAGSEGURO_API_URL}/v3/transactions/{transction_code}"
            response = requests.get(url=url, headers=headers)
            if response.status_code == 200:
                return json.loads(response.text)
            else:
                error = response.json()
                logger.error(f"PagSeguro get transaction failed: {error}, status_code: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error encoding credentials: {e}")
            return HttpResponse(content=str(e), status=400)


class PaymentFix(BasePaymentMultiVN):
    def simple_process(self, request, count_discount_code_applied, price_reducing_code, membership, discount_percent,
                       total_amount, vnd_amount,
                       customer_name, customer_email, phone, _type, order_id, crm_id, method='MOMO', lead_source=''):
        discount_code = 'VNTEL'

        if count_discount_code_applied:
            if price_reducing_code:
                DiscountCode.count_apply(price_reducing_code)
        try:
            voucher_list = voucher_util.get_voucher_list(order_id)
        except:
            voucher_list = False
        if not voucher_list:
            if method == "MOMO":
                voucher_list = MomoReturn().gen_voucher_for_new_case(order_id, crm_id, membership, 1,
                                                                     discount_percent, discount_code,
                                                                     total_amount, vnd_amount, price_reducing_code, lead_source,
                                                                     customer_name, phone, customer_email,
                                                                     data_type=_type)
            else:
                voucher_list = PayooNotify().gen_voucher_for_new_case(order_id, crm_id, membership, 1,
                                                                      discount_percent, discount_code,
                                                                      total_amount, vnd_amount, price_reducing_code, lead_source,
                                                                      customer_name, phone, customer_email,
                                                                      data_type=_type)
        name = 'quý khách hàng'
        customer_email = 'EMAIL'
        return render(request, self.get_template('VN'),
                      {"voucher_list": voucher_list, "customer_email": customer_email, 'name': customer_name,
                       'discount_code': discount_code})

    def base_zoho(self, request, order_id, crm_id, method='MOMO', lead_source=''):  # TODO get lead_source from CRM
        _type = request.GET.get('lead_or_deal', 'LEAD')
        discount_code = request.GET.get('discount_code', 'VNTEL')
        # TODO: discount_code can get from zoho
        count_discount_code_applied = True
        flag = 1
        name = ''
        email = ''
        phone = ''
        membership = ''
        price_reducing_code = ''
        if _type == 'LEAD':
            lead_info = zoho.get_lead_by_lead_id(crm_id)
            if lead_info:
                json_data = json.loads(lead_info)["data"][0]
                email = json_data.get('Email')
                if not email:
                    flag = 0
                membership = zoho.get_membership(json_data)
                lead_status = json_data['Lead_Status']
                assert f"Already Paid - {method}".lower() == lead_status.lower()
                if not membership:
                    membership = 'lifetime_membership'
                name = json_data['Full_Name']
                phone = json_data['Phone']
                price_reducing_code = request.GET.get('price_reducing_code', '')
                if not price_reducing_code:
                    price_reducing_code = json_data.get('Discount_Code', '') \
                        if json_data.get('Discount_Code') not in ('null', 'None', None) else ''
            else:
                flag = 0
        else:
            deal_info = zoho.get_deal_from_deal_zoho(crm_id)
            if deal_info:
                if 'Code' in deal_info:
                    if deal_info['Code'] is not None and deal_info['Code'] not in ('None', 'null'):
                        return HttpResponse("This deal already had a voucher, please check CRM")
                email = deal_info.get('Email')
                if not email:
                    customer_info = zoho.get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
                    email = customer_info.get('Email')
                name = deal_info['Deal_Name']
                phone = deal_info['Phone_number']
                price_reducing_code = request.GET.get('price_reducing_code', '')
                if not price_reducing_code:
                    price_reducing_code = deal_info.get('Discount_Code', '') if deal_info.get('Discount_Code') != 'null' else ''

                # membership = zoho.package_sold_to_membership(deal_info['Package_sold'])
                membership = zoho.get_membership(deal_info)
            else:
                flag = 0
        if not flag:
            return
        data = {
            'id': '',
            'customer_name': name,
            'customer_email': email,
            'phone': phone,
            'membership': membership,
            'type': _type,
            'price_reducing_code': price_reducing_code
        }
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        currency = 'vnd'
        price_reducing_code = data.get('price_reducing_code', '')

        order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

        return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                   discount_percent,
                                   total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                   order_id, crm_id,
                                   method=method, lead_source=lead_source)


class MomoFix(PaymentFix):
    def get(self, request):
        API_KEY = request.GET.get('api_key')
        if API_KEY == settings.API_KEY:
            order_id = request.GET.get('order_id', '')
            # request_id = request.GET.get('request_id', '')
            if order_id:
                return self.base_momo_request_id(request, order_id)
            # crm_id = payment_portal.MomoTweak.get_user_id(order_id)
            # return self.base_zoho(request, order_id, crm_id, method='MOMO')

    # def manual(self, request):
    #     data = request.GET
    #     _type = 'LEAD'
    #     count_discount_code_applied = True
    #     order_id = data.get('order_id')
    #     crm_id = payment_portal.MomoTweak.get_user_id(order_id)
    #     customer_name = data.get('customer_name')
    #     customer_email = data.get('customer_email')
    #     phone = data.get('phone')
    #     membership = data.get('membership')
    #     _type = data.get('type', _type)
    #     discount_code = data.get('discount_code', 'TELVI')
    #     currency = 'vnd'
    #     lead_source = data.get('lead_source', 'unknown')
    #     if data.get('requestId'):
    #         requestId = data.get('requestId')
    #         _ = payment_portal.MomoTweak.break_info(requestId)
    #         try:
    #             membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
    #             lead_source = _[7]
    #         except ValueError:
    #             logger.warning(f'Old payoo payment {_}')
    #             return render(request, self.get_fail_template('VN'),
    #                           {"error_message": "Your payment did not go through. Please try again"})
    #     order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
    #     vnd_amount = amount_order
    #     total_amount = self.convert_to_usd(amount_order, currency='vnd')
    #     discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))
    #     price_reducing_code = ''
    #
    #     return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
    #                                discount_percent,
    #                                total_amount, vnd_amount, customer_name, customer_email, phone, _type,
    #                                order_id, crm_id,
    #                                lead_source=lead_source,
    #                                )

    def base_log(self, request):
        data_post = request.GET.dict()
        return MomoReturn().process(request, data_post)

    def base_momo_request_id(self, request, order_id):
        count_discount_code_applied = True
        currency = 'vnd'
        data = request.GET.dict()
        if order_id:
            # requestId = data.get('requestId')
            # _ = payment_portal.MomoTweak.break_info(requestId)
            data = payment_portal.MomoTweak.get_data(order_id)
            # try:
            #     membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
            #     lead_source = _[7]
            # except ValueError:
            #     logger.warning(f'Old payoo payment {_}')
            #     return render(request, self.get_fail_template('VN'),
            #                   {"error_message": "Your payment did not go through. Please try again"})
            customer_name = data.get('name', '')
            crm_id = data.get('crm_id', '')
            membership = data.get('membership', '')
            discount_code = data.get('discount_code', '')
            price_reducing_code = data.get('price_reducing_code', '')
            customer_email = data.get('email', '')
            phone = data.get('phone', '')
            lead_source = data.get('lead_source', '')
            _type = data.get('data_type', '')
            order_description, amount_order = self.get_first_discount_amount_and_description(membership,
                                                                                             discount_code=discount_code,
                                                                                             currency=currency)
            # vnd_amount = amount_order
            vnd_amount = data.get('actual_amount', amount_order)
            total_amount = self.convert_to_usd(vnd_amount, currency='vnd')
            discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

            return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                       discount_percent,
                                       total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                       order_id, crm_id,
                                       lead_source=lead_source)


class PayooFix(PaymentFix):

    def manual(self, request):
        _type = 'DEAL'
        count_discount_code_applied = True
        data = request.GET
        order_id = data.get('order_id')
        crm_id, session = payment_portal.PayooTweak.get_crm_id_and_session(order_id)
        customer_name = data.get('customer_name')
        customer_email = data.get('customer_email')
        phone = data.get('phone')
        membership = data.get('membership')
        _type = data.get('type', _type)
        discount_code = data.get('discount_code', 'VNTEL')
        currency = 'vnd'
        if session:
            _ = payment_portal.PayooTweak.break_info(session)
            try:
                membership, phone, customer_email, discount_code, price_reducing_code, _type, name = _[:7]
                lead_source = _[7]
            except (ValueError, IndexError):
                logger.info(f'Old payoo payment {_}')
                return render(request, 'pages/payoo.html', {'error_message': 'NOTIFY_RECEIVED'})
        order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
        vnd_amount = amount_order
        total_amount = self.convert_to_usd(amount_order, currency='vnd')
        discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))
        price_reducing_code = ''
        lead_source = ''
        return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                   discount_percent,
                                   total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                   order_id, crm_id,
                                   lead_source=lead_source)

    def base_log(self, request):
        # data_post = {}
        # data_post = request.GET.dict()
        request.POST = request.GET
        return PayooNotify().post(request)

    def base_payoo_order_id(self, request, order_id):
        currency = 'vnd'
        count_discount_code_applied = True
        data = payment_portal.PayooTweak.get_data(order_id)

        if data:
            try:
                customer_name = data.get('name', '')
                crm_id = data.get('crm_id', '')
                membership = data.get('membership', '')
                discount_code = data.get('discount_code', '')
                price_reducing_code = data.get('price_reducing_code', '')
                customer_email = data.get('email', '')
                phone = data.get('phone', '')
                lead_source = data.get('lead_source', '')
                _type = data.get('data_type', '')
                order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
                # vnd_amount = amount_order
                vnd_amount = data.get('actual_amount', amount_order)
                total_amount = self.convert_to_usd(vnd_amount, currency='vnd')
                discount_percent = self.get_discount_percent(discount_code, 'vnd', float(vnd_amount), str(membership))

                return self.simple_process(request, count_discount_code_applied, price_reducing_code, membership,
                                           discount_percent,
                                           total_amount, vnd_amount, customer_name, customer_email, phone, _type,
                                           order_id, crm_id,
                                           method='PAYOO', lead_source=lead_source)
            except Exception as e:
                logger.error(f'Error in PayooFix base_payoo_order_id: {e}')
                raise e

        return HttpResponse("Order ID not found")


class ShopeeFix(ShopeeNotify):
    _check_ip = False
    _check_signature = False

    def post(self, request):
        API_KEY = request.GET.get('api_key')
        if API_KEY == settings.API_KEY:
            try:
                return self.process(request, request.body)
            except:
                logger.exception(f'Shoppe Post :: {dict(request.POST.dict())} {request.body}')

    def get(self, request):
        API_KEY = request.GET.get('api_key')
        if API_KEY == settings.API_KEY:
            return self.process(request, json.dumps(request.GET.dict()))


@validate_membership_decorator
class PayooForm(BasePaymentMultiVN):
    http_method_names = ['get']
    prefix_default = 'VNTEL'

    def get(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', self.prefix_default)
        currency = request.POST.get('currency', '')
        _type = request.GET.get('type', 'LEAD')
        lead_source = request.GET.get('lead_source', '')
        combo = request.GET.get('combo', '')
        if not record_id:
            record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        combo_obj = None
        if combo:
            combo_obj = Combo.get_combo_by_id(combo)
        if combo_obj is not None:
            order_description, amount_order = combo_obj.get_total_info()
        else:
            combo = False
            order_description, amount_order = self.get_first_discount_amount_and_description(membership,
                                                                                             discount_code=discount_code,
                                                                                             currency=currency)
        parsed_url = urlparse(request.META.get('HTTP_REFERER', 'Direct'))
        return HttpResponse(json.dumps(payment_portal.generate_payoo_params(amount_order,
                                                                            order_description, membership, name, phone,
                                                                            email, record_id, discount_code, data_type=_type,
                                                                            lead_source=lead_source,
                                                                            domain=f'{parsed_url.scheme}://{parsed_url.netloc}',
                                                                            combo=combo)
                                       ), content_type='application/json')


@validate_membership_decorator
class MomoUrl(BasePaymentMultiVN):
    """
    GET: api to get momo_url
    """
    http_method_names = ['get']
    prefix_default = 'VNTEL'

    def get_momo_pay_url(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', self.prefix_default)
        currency = request.POST.get('currency', '')
        _type = request.GET.get('type', 'LEAD')
        lead_source = request.GET.get('lead_source', '')
        combo = request.GET.get('combo', '')
        if not record_id:
            record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        combo_obj = None
        if combo:
            combo_obj = Combo.get_combo_by_id(combo)
        if combo_obj is not None:
            order_description, amount_order = combo_obj.get_total_info()
        else:
            combo = False
            order_description, amount_order = self.get_first_discount_amount_and_description(membership,
                                                                                             discount_code=discount_code,
                                                                                             currency=currency)
        try:
            return payment_portal.generate_momo_url(record_id, membership, amount_order, order_description,
                                                    discount_code, email, phone, name, _type, lead_source=lead_source,
                                                    combo=combo
                                                    )
        except Exception as e:
            logger.error('Exception call momo url {}'.format(e))
            return 'https://elsaspeak.com'

    def get(self, request):
        pay_url = self.get_momo_pay_url(request)
        return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')

class HandlePaymentFailCases(BasePaymentMultiVN):
    @pf.run_async_in_thread
    def saving_payment_fail_case(self, tx, method, email, message, payment_data):
        PaymentFailCases.update_or_create(tx=tx, email=email, message=message, data=payment_data, method=method)

    @pf.run_async_in_thread
    def update_status(self, tx, message):
        fail_case = PaymentFailCases.get_fail_case(tx=tx)
        if fail_case:
            PaymentFailCases.update_status(tx=tx, flag=True, message=message)
