import json
import logging
import time
from urllib.parse import urlparse

import requests
import uuid
import base64
from django.shortcuts import redirect
from django.http import HttpResponse, JsonResponse
from django.conf import settings

from api.views_fundiin import CreateOrder
from api.models import ChatbotLead, Subscription
from api.views import PhoneVerification, PhoneVerificationExternalVoucher
from combo.models import Combo
from configuration.data import configuration
from discount.models import DiscountCodeRestriction, GotitDiscountCode, SodexotDiscountCode
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst, PACKAGES
from elsawebsite.utils.currency_format import two_decimal_number, currency_mapping
from elsawebsite.utils.throttling import real_ip
from zohoelsa.models import Leads

from elsawebsite.utils import zoho, payment_portal, gsheet
from elsawebsite.utils import get_device, get_country
from elsawebsite.utils.zoho_helpers import email_validator, check_phone
from elsawebsite.utils.gotit_api import GotItAPI
from elsawebsite.utils.sodexo_api import SodexoAPI
from elsawebsite.crm_views import PaymentCOD, BaseLeadView

DEFAULT_PREFIX = 'VNTEL'


logger = logging.getLogger(__name__)


class DiscountAPI(BaseLeadView):
    http_method_names = ['post']
    gen_payment_params = False
    default_currency = 'vnd'
    payment_method = 'payoo'

    def update_crm(self, data):
        unused_money = data.get('unused_money', 0)
        data['new_price'] -= unused_money
        data['crm_amount'] = data['new_price']
        _dict_tmp = data.get('dict_package_price_data', {})
        data['amount_dict'] = {}
        currency_check = currency_mapping(data['currency']).lower()
        if currency_check != 'vnd':
            global_configuration = configuration()
            if currency_check == 'thb':
                _ratio = global_configuration.get('THBVND') or settings.CRM_THB_VND_RATIO
            elif currency_check == 'idr':
                _ratio = global_configuration.get('IDRVND') or settings.CRM_IDR_VND_RATIO
            elif currency_check == 'twd':
                _ratio = global_configuration.get('TWDVND') or settings.CRM_TWD_VND_RATIO
            elif currency_check == 'hkd':
                _ratio = global_configuration.get('HKDVND') or settings.CRM_HKD_VND_RATIO
            elif currency_check == 'jpy':
                _ratio = global_configuration.get('JPYVND') or settings.CRM_JPY_VND_RATIO
            elif currency_check == 'sgd':
                _ratio = global_configuration.get('SGDVND') or settings.CRM_SGD_VND_RATIO
            else:
                _ratio = self.get_cc_ration(data['currency'], 'VND')
            data['crm_amount'] = int(data['new_price'] * _ratio)
            data['amount_dict'] = {name: int((_dict_tmp[name][1] - unused_money) * _ratio) for name in _dict_tmp}
        else:
            data['amount_dict'] = {name: int(round(_dict_tmp[name][1], -3) - unused_money) for name in _dict_tmp}

        if data['type'] == 'LEAD':
            self.update_crm_lead(data)
        else:
            self.update_crm_deal(data)

    @staticmethod
    def update_crm_deal(data):
        # update lead to database
        # zoho.update_crm_field_deal(data['crm_id'], 'Discount_Code', data['voucher'])
        zoho.update_crm_fields(data['crm_id'],  # WEB-813
                               {
                                   'Discount_Code': data['voucher'],
                                   'Amount': int(data['crm_amount']),
                                   'amount_dict': data['amount_dict'],
                                   'quantity_package': data['membership'],
                                   'combo_id': data.get('combo', ''),
                                   'combo_name': data.get('combo_name', ''),
                                   'package_payment': data['membership'],
                               },
                               _type="DEAL",
                               all_data=data)

    @staticmethod
    def update_crm_lead(data):
        # update lead to database
        try:
            # lead = Leads.objects.get(CRMID=data['crm_id'])
            # lead.discount_code = data['voucher']
            # lead.save()
            Leads.objects.filter(CRMID=data['crm_id']).update(discount_code=data['voucher'])
        except Exception as e:
            logger.exception('update lead utm_source database fail')
        # zoho.update_crm_field_lead(data['crm_id'], 'Discount_Code', data['voucher'])
        zoho.update_crm_fields(data['crm_id'],  # WEB-813
                               {
                                   'Discount_Code': data['voucher'],
                                   'Amount': int(data['crm_amount']),
                                   'Lead_Source': data['lead_source'],
                                   'Package': data['membership'],
                                   'Discount_Code_Selling_Price': data['discount_code'],
                                   'amount_dict': data['amount_dict'],
                                   'quantity_package': data['membership'],
                                   'combo_id': data.get('combo', ''),
                                   'combo_name': data.get('combo_name', ''),
                                   'package_payment': data['membership'],
                               },
                               _type="LEAD",
                               all_data=data)

    def check_first_price_combo(self, data):
        if data['combo']:
            combo = Combo.get_combo_by_id(data['combo'])
            if combo:
                if data['currency']:
                    if combo.combo_currency.lower() != data['currency'].lower():
                        return False
                else:
                    data['currency'] = combo.combo_currency
                order_description, amount_order = combo.get_total_info()
                if amount_order:
                    if not data['price'] or (data['price'] and data['price'] < amount_order):
                        data['price'] = amount_order
                    data['combo_obj'] = combo
                    data['combo_name'] = combo.combo_name
                    return order_description
        return False

    def check_first_price(self, data):
        """
        check price value in data, update it if it empty
        :param data: Dictionary object (mutable)
        :return:
        """
        discount_first = DiscountFirst(data['discount_code'], data['currency'])
        price = discount_first.check_price(data['price'], data['membership'])
        if price:
            data['price'] = price
            return discount_first.get(data['membership'])['order_description']
        return False

    @staticmethod
    def bad_price_response():
        logger.debug(f'Discount Post :: Bad price')
        return {
            'status': 'Bad Request',
            'is_valid': False,
            'message': 'Bad price'
        }

    @staticmethod
    def code_non_exist_response():
        logger.debug(f'Discount Post :: Non-existed code')
        return {
            'status': 'Bad Request',
            'is_valid': False,
            'message': 'Non-existed code'
        }

    @staticmethod
    def checked_response(reason):
        logger.debug(f'Discount Post :: {reason}')
        return {
            'status': 'Bad Request',
            'is_valid': False,
            'message': reason
        }

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        try:
            crm_id = data["crm_id"]
            if not crm_id:  # somewhere, crm_id = false in javascript
                if data['phone']:
                    crm_id = Leads.get_by_phone(data['phone']).get('CRMID', 'false')
                elif data['email']:
                    crm_id = Leads.get_by_email(data['email']).get('CRMID', 'false')
            if not crm_id:
                crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
            if settings.NON_ZOHO_PREFIX not in crm_id and  not crm_id.isdigit():
                crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"

            data['crm_id'] = crm_id
        except:
            logger.exception('discount api check crm id')
            # TODO: monitor log

        if 'check_external_vouchers' not in data:
            data['check_external_vouchers'] = []
        payoo_params = {}
        momo_url = {}
        payoo_qr = {}
        shopee_qr = {}
        shopee = {}
        _vnpay = {}
        _momo_postpaid = {}
        # if self.gen_payment_params or is_valid:
        # refactor for gotit voucher - remove gen payment param from check discount - gen only with pay button
        if self.gen_payment_params:
            logger.info(f'FAMILY PLAN: [gen_params] crm_id={data["crm_id"]} method={data["method"]} site_code={data.get("site_code", "")!r} mode_multiple_onetime={data.get("mode_multiple_onetime", "")!r} multiple_onetime_type={data.get("multiple_onetime_type", "")!r}')
            # or if method is not payoo (default) - that means you chose method
            if data['method'] == 'payoo':
                logger.info(f'FAMILY PLAN: generate_payoo_params')
                payoo_params = payment_portal.generate_payoo_params(new_price, order_description, data['membership'],
                                                                    data['name'], data['phone'], data['email'], data['crm_id'],
                                                                    data['discount_code'],
                                                                    price_reducing_code=data['voucher'], data_type=data['type'],
                                                                    lead_source=data['lead_source'],
                                                                    check_external_vouchers=data['check_external_vouchers'],
                                                                    domain=data.get('domain', settings.DOMAIN),
                                                                    combo=data.get('combo'),
                                                                    is_upgrade=data['is_upgrade'],
                                                                    user_id=data.get('user_id', ''),
                                                                    site_code=data.get('site_code', ''),
                                                                    mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                                    multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                                    )
            if data['method'] == 'qr-code' or data['method'] == 'qr':
                logger.info(f'FAMILY PLAN: generate_payoo_qr')
                payoo_qr = {
                    'payoo_qr': payment_portal.generate_payoo_qr(new_price,
                                                                 order_description, data["membership"], data['name'],
                                                                 data['phone'],
                                                                 data['email'], data['crm_id'], data['discount_code'],
                                                                 data_type=data['type'],
                                                                 lead_source=data['lead_source'],
                                                                 price_reducing_code=data['voucher'],
                                                                 check_external_vouchers=data['check_external_vouchers'],
                                                                 combo=data.get('combo'),
                                                                 is_upgrade=data['is_upgrade'],
                                                                 user_id=data.get('user_id', ''),
                                                                 site_code=data.get('site_code', ''),
                                                                 mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                                 multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                                 )
                }
            if data['method'] == 'momo':
                momo_url = {
                    'momo_url': payment_portal.generate_momo_url(data['crm_id'], data['membership'], new_price, order_description,
                                                                 data['discount_code'], data['email'], data['phone'],
                                                                 data['name'],
                                                                 data['type'], price_reducing_code=data['voucher'],
                                                                 lead_source=data['lead_source'],
                                                                 check_external_vouchers=data['check_external_vouchers'],
                                                                 combo=data.get('combo'),
                                                                 is_upgrade=data['is_upgrade'],
                                                                 user_id=data.get('user_id', ''),
                                                                 site_code=data.get('site_code', ''),
                                                                 mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                                 multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                                 )
                }
            if data['method'] == 'shopee-qr':
                shopee_qr = {
                    data['method']: payment_portal.generate_shopee_qr(data['crm_id'], data['membership'], new_price, order_description,
                                                                      data['discount_code'], data['email'], data['phone'],
                                                                      data['name'],
                                                                      data['type'], price_reducing_code=data['voucher'],
                                                                      lead_source=data['lead_source'],
                                                                      check_external_vouchers=data['check_external_vouchers'],
                                                                      combo=data.get('combo'),
                                                                      original_price=data.get('price', new_price),
                                                                      is_upgrade=data['is_upgrade'],
                                                                      user_id=data.get('user_id', ''),
                                                                      site_code=data.get('site_code', ''),
                                                                      mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                                      multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                                      )
                }
            if data['method'] == 'shopee-mobile':
                shopee = {
                    data['method']: payment_portal.generate_shopee_mobile(data['crm_id'], data['membership'], new_price, order_description,
                                                                          data['discount_code'], data['email'], data['phone'],
                                                                          data['name'],
                                                                          data['type'], price_reducing_code=data['voucher'],
                                                                          lead_source=data['lead_source'],
                                                                          check_external_vouchers=data['check_external_vouchers'],
                                                                          combo=data.get('combo'),
                                                                          original_price=data.get('price', new_price),
                                                                          is_upgrade=data['is_upgrade'],
                                                                          user_id=data.get('user_id', ''),
                                                                          site_code=data.get('site_code', ''),
                                                                          mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                                          multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                                          )
                }
            if data['method'] == settings.VNPAY_METHOD:
                _vnpay = {
                    data['method']:
                        payment_portal.generate_vnpay_params(data['crm_id'], data['membership'], new_price, data['currency'],
                                                     order_description,
                                                     data['discount_code'], data['email'], data['phone'],
                                                     data['name'],
                                                     data['type'], price_reducing_code=data['voucher'],
                                                     lead_source=data['lead_source'],
                                                     check_external_vouchers=data['check_external_vouchers'],
                                                     combo=data.get('combo'),
                                                     user_ip=data['user_ip'],
                                                     is_upgrade=data['is_upgrade'],
                                                     user_id=data.get('user_id', ''),
                                                     site_code=data.get('site_code', ''),
                                                     mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                     multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                     )
                }
            if data['method'] == settings.MOMO_POSTPAID_METHOD:
                _momo_postpaid = {
                    'postpaid_momo_url':
                    payment_portal.generate_postpaid_momo_url(data['crm_id'], data['membership'], new_price,
                                                              order_description,
                                                              data['discount_code'], data['email'], data['phone'],
                                                              data['name'],
                                                              data['type'], price_reducing_code=data['voucher'],
                                                              lead_source=data['lead_source'],
                                                              check_external_vouchers=data['check_external_vouchers'],
                                                              combo=data.get('combo'),
                                                              all_data=data
                                                         )
                }

            self.mark_using_unique_internal_voucher(data['voucher'])
            self.mark_using_external_vouchers(email=data['email'], external_vouchers=data['check_external_vouchers'])
        return {
            **payoo_params,
            **momo_url,
            **payoo_qr,
            **shopee_qr,
            **shopee,
            **_vnpay,
            **_momo_postpaid,
        }

    def mark_using_unique_internal_voucher(self, price_reducing_code):
        try:
            if price_reducing_code:
                DiscountSecond(price_reducing_code).start_using_unique_code()
        except:
            logger.exception(f'mark_using_unique_internal_voucher {price_reducing_code}')

    @staticmethod
    def check_restriction(restriction, data):
        """
        Check if data pass the retriction
        :param restriction: restriction model's object
        :param data: post data
        :return: is_pass <boolean>, reason <string>
        """
        allow = restriction.allow
        if 'email' in allow:
            if 'email' not in data:
                return False, 'Missing email'
            gsheet_urls = allow['email']
            for gsheet_url in gsheet_urls:
                if gsheet.is_exist(data['email'], gsheet_url):
                    return True, ''
        return False, allow.get('message', 'Your email is not valid')

    def get_new_price(self, discount_second, data):
        return discount_second.price(data['discount_code'], data['currency'], data['membership'])

    def check_external_vouchers(self, vouchers, crm_id):
        print(f'check_external_vouchers(vouchers={vouchers}, crm_id={crm_id})')
        """
        :param vouchers: [{ provider: 'gotit', vouchers: ['voucher1'], total_amount: 0 }]
        :param crm_id
        :returns: check if voucher is using by an user -> if not, call provider API
        [{
            'provider': 'gotit',
            'vouchers': [
                {
                    'voucher': 'voucher1',
                    'amount': 0,
                    'currency': 'vnd',
                    'valid': True  # not using, not used
                }
            ],
            'total_amount': 0,
            'valid_vouchers_str': 'GOT_IT_VOUCHER1,GOT_IT_VOUCHER2'
        }]
        """
        output = []
        for val in vouchers:
            if val['provider'] == 'gotit':
                reformat_vouchers = []
                valid_vouchers = []
                total_amount = 0
                for voucher in val['vouchers']:
                    if len(voucher) > 0:
                        _voucher = {
                            'voucher': voucher,
                            'amount': 0,
                            'currency': 'vnd',
                            'valid': False
                        }
                        used, using = GotitDiscountCode.is_used(voucher)
                        if not used and not using:
                            _voucher = GotItAPI.check_voucher(voucher)
                        reformat_vouchers.append(_voucher)
                        if _voucher['valid']:
                            total_amount += _voucher['amount']
                            valid_vouchers.append(voucher)
                output.append({
                    "provider": val['provider'],
                    "vouchers": reformat_vouchers,
                    "valid_vouchers_str": ",".join(valid_vouchers),
                    "total_amount": total_amount,
                })
            elif val['provider'] == 'sodexo':
                checking_vouchers = []
                for voucher in val['vouchers']:
                    if len(voucher) > 0:
                        used, using = SodexotDiscountCode.is_used(voucher)
                        print(voucher, used, using)
                        if not used and not using:
                            checking_vouchers.append(voucher)
                checked = SodexoAPI.check_vouchers(checking_vouchers, crm_id)
                output.append(checked)
        return output

    def mark_using_external_vouchers(self, email, external_vouchers):
        for val in external_vouchers:
            if val['provider'] == 'gotit' and len(val['vouchers']) > 0:
                for data in val['vouchers']:
                    if data['valid']:
                        GotitDiscountCode.new(code=data['voucher'], user_id=email)
            elif val['provider'] == 'sodexo' and len(val['vouchers']) > 0:
                for data in val['vouchers']:
                    if data['valid']:
                        SodexotDiscountCode.new(code=data['voucher'], user_id=email)

    def _update_data_and_crm_no_discount(self, data):
        data['voucher'] = ''  # avoid passing invalid data to post-payment process
        data['new_price'] = data['price']
        if not data['combo']:
            memberships, dict_package_price_data = self.get_amount_multi(
                data["membership"],
                discount_code=data['discount_code'],
                currency=data['currency']
            )
        else:
            memberships, dict_package_price_data = data['combo_obj'].get_amount_multi()
        data['dict_package_price_data'] = dict_package_price_data
        data['memberships'] = memberships
        if data['crm_id']:
            self.update_crm(data)

    def handle(self, data):
        if data['combo']:
            # add combo_obj to data
            order_description = self.check_first_price_combo(data)
        else:
            order_description = self.check_first_price(data)
        if not order_description:
            return self.bad_price_response()
        data['check_external_vouchers'] = self.check_external_vouchers(data['external_vouchers'], data['crm_id'])
        print(f'check_external_vouchers: {data["check_external_vouchers"]}')
        sum_amount_external_vouchers = sum([obj['total_amount'] for obj in data['check_external_vouchers']])

        discount_second = None
        data['new_price'] = data['price']
        data['is_upgrade'] = False
        unused_money = 0
        if data['site_code'] and data['session_token']:
            data['is_upgrade'] = True
            unused_money = self.get_unused_money(data['session_token'], data['currency'], data['site_code'])
            data['unused_money'] = unused_money
        # allow second discount on combo (calculate reducing money on each product)
        # if data['voucher'] and not data['combo']:
        if data['voucher'] and (not data['combo'] or data['combo_obj'].allow_discount):  # CASE 1
            discount_second = DiscountSecond(data['voucher'])
            # TODO: correct message for using/used code
            if not discount_second.code:  # CASE 1.1:  no discount found
                self._update_data_and_crm_no_discount(data)
                return {
                    'check_external_vouchers': data['check_external_vouchers'],
                    **self.code_non_exist_response(),
                    **self.generate_payment_params(False, data['price'] - unused_money, order_description, data),
                }
            try:
                restriction = DiscountCodeRestriction.get(data['voucher'])
                if restriction:
                    is_pass, reason = self.check_restriction(restriction, data)
                    if not is_pass:
                        return self.checked_response(reason)
            except:
                logger.exception('Check discount restriction')
        else:  # CASE2: no voucher or combo not allow discount
            self._update_data_and_crm_no_discount(data)
        try:
            # Step 1: check internal discount
            can_apply, is_valid, new_price, message = False, False, data['price'], 'Non-existed code'
            # (can_apply, is_valid, message) is for checking discount_second only
            if discount_second:   # CASE 1.2:  discount found
                can_apply = discount_second.code.can_apply(data['method'])  # if not -> go to exception
                is_valid = discount_second.code.is_valid(data['discount_code'], data['currency'], data['lead_source'])
                # new_price = self.get_new_price(discount_second, data)
                # CASE 1.2.1:  discount can be applied
                if not data['combo']:
                    memberships, dict_package_price_data = self.get_amount_second_discount_multi(
                        data["membership"],
                        discount_second=discount_second,
                        discount_code=data['discount_code'],
                        currency=data['currency'],
                        method=data['method'],
                    )
                else:
                    memberships, dict_package_price_data = data['combo_obj'].get_amount_second_discount_multi(
                        discount_second=discount_second
                    )
                _order_description, new_price = self.get_total_info(memberships, dict_package_price_data)
                if is_valid and data['crm_id']:
                    # do not count external voucher reducing amount
                    data['new_price'] = new_price  # note: keep internal reducing only for later step
                    data['dict_package_price_data'] = dict_package_price_data
                    data['memberships'] = memberships
                    self.update_crm(data)
                if not (can_apply and is_valid):  # this code will not run (go to exception instead)
                    self._update_data_and_crm_no_discount(data)

            # Handle upgrade flow
            if data['site_code'] and data['session_token']:
                new_price = new_price - unused_money

            # Step 2: handle new-price and external discount and generate payment params
            if new_price == 0 and data['membership'] in PACKAGES:  # free voucher
                # send sms data['phone']
                # TODO: support combo and multiple membership
                signature = PhoneVerification.send_code(data['phone'], data['voucher'], data['membership'])

                return {
                    'status': 'OK',
                    'free_voucher': {
                        'signature': signature,
                        'phone': data['phone'],
                        'membership': data['membership'],
                    },
                    'can_apply': can_apply,
                    'is_valid': is_valid,
                    'new_price': new_price,
                    'message': is_valid if is_valid else message,
                }
            elif new_price <= sum_amount_external_vouchers and data['membership'] in PACKAGES:
                # TODO: support combo and multiple membership
                obj = data
                obj['price_reducing_code'] = data['voucher']
                obj.pop('voucher', None)
                signature = PhoneVerificationExternalVoucher.send_sms_code(**data)

                return {
                    'status': 'OK',
                    'free_voucher': {
                        'signature': signature,
                        'phone': data['phone'],
                        'membership': data['membership'],
                        'external': True
                    },
                    'can_apply': can_apply,
                    'is_valid': is_valid,
                    'new_price': new_price,
                    'message': is_valid if is_valid else message,
                }
            else:
                return {
                    'check_external_vouchers': data['check_external_vouchers'],
                    'status': 'OK',
                    'can_apply': can_apply,
                    'is_valid': is_valid,
                    'new_price': new_price,
                    'actual_amount': new_price - sum_amount_external_vouchers,
                    'message': is_valid if is_valid else message,
                    **self.generate_payment_params(is_valid, new_price, order_description, data)
                }
        except ValueError as e:  # CASE 1.2.2:  discount can not be applied
            logger.debug(f'Discount Post :: Invalid code: {str(e)}')
            self._update_data_and_crm_no_discount(data)
            return {
                'check_external_vouchers': data['check_external_vouchers'],
                'status': 'OK',
                'is_valid': False,
                'message': str(e),
                **self.generate_payment_params(False, data['price'], order_description, data)
            }

    @staticmethod
    def _get_paywall_mode_multiple_onetime(site_code, country='VN', language='vi'):
        """Fetch product catalog paywall and return mode_multiple_onetime and multiple_onetime_type."""
        if not site_code:
            logger.info(f'FAMILY PLAN: [catalog] site_code is empty, skipping catalog call')
            return {'mode_multiple_onetime': '', 'multiple_onetime_type': ''}
        url = (
            f'{settings.PRODUCT_CATALOG_URL}/v1/site/{site_code}/paywall'
            f'?country={country}&language={language}&reset_cache=true'
        )
        try:
            res = requests.get(url, timeout=(4, 8))
            if res.status_code != 200:
                logger.warning('Product catalog paywall request failed: %s %s', res.status_code, url)
                return {'mode_multiple_onetime': '', 'multiple_onetime_type': ''}
            payload = res.json()
            logger.info(f'FAMILY PLAN: [catalog] site_code={site_code!r} status={res.status_code} mode={payload.get("mode_multiple_onetime")} type={payload.get("multiple_onetime_type")}')
            site = payload.get('site') or {}
            mode = payload.get('mode_multiple_onetime') or site.get('mode_multiple_onetime')
            otype = payload.get('multiple_onetime_type') or site.get('multiple_onetime_type')
            if mode is not None and not isinstance(mode, str):
                mode = str(mode).lower() if mode else ''
            return {
                'mode_multiple_onetime': mode if mode is not None else '',
                'multiple_onetime_type': otype if otype is not None else '',
            }
        except Exception as e:
            logger.warning('Product catalog paywall fetch failed: %s', e, exc_info=True)
            return {'mode_multiple_onetime': '', 'multiple_onetime_type': ''}

    def get_data(self, data_dict, request):
        parsed_url = urlparse(request.META.get('HTTP_REFERER', 'Direct'))

        site_code = data_dict.get('site_code', '')
        country = get_country(request)
        country_param = country.upper() if country else 'VN'
        language = (request.LANGUAGE_CODE or 'vi').lower()
        paywall_mode = self._get_paywall_mode_multiple_onetime(site_code, country=country_param, language=language)

        data = {
            'voucher': data_dict.get('voucher', ''),
            # TODO: raise error on staging if missing discount_code
            'discount_code': data_dict.get('discount_code', self.prefix_default),
            'lead_source': data_dict.get('lead_source', ''),
            'membership': data_dict.get('membership') or None,
            'price': float(data_dict.get('price', 0)),
            'name': data_dict.get('name', ''),
            'email': data_dict.get('email', ''),
            'phone': data_dict.get('phone', ''),
            'currency': data_dict.get('currency', self.default_currency).lower(),
            'crm_id': data_dict.get('crm_id', '') or data_dict.get('record_id', ''),
            'type': data_dict.get('type', 'LEAD'),
            'method': data_dict.get('method', '') or self.payment_method,
            'order_no': data_dict.get('order_no', ''),
            'session_token': data_dict.get('session_token', ''),
            'user_id': data_dict.get('user_id', ''),
            'site_code': site_code,
            'pay_with_account': data_dict.get('pay_with_account', ''),
            'web_tracking_lead_source': data_dict.get('web_tracking_lead_source', data_dict.get('lead_source', '')),
            'query_dict': self.get_query_dict(request),
            'cookie': request.COOKIES,
            'user_ip': real_ip(request),
            'device': get_device(request),
            'external_vouchers': [],
            'domain': f'{parsed_url.scheme}://{parsed_url.netloc}',
            'combo': int(data_dict.get('combo', 0)),
            'country': country,
            'language': request.LANGUAGE_CODE,
            'mode_multiple_onetime': paywall_mode['mode_multiple_onetime'],
            'multiple_onetime_type': paywall_mode['multiple_onetime_type'],
        }
        if data_dict.getlist('external_vouchers[]'):
            external_vouchers = data_dict.getlist('external_vouchers[]', [])
            if len(external_vouchers) > 0 and len(external_vouchers[0]) > 0:
                data['external_vouchers'].append({
                    'provider': data_dict.get('external_provider', 'gotit'),
                    'vouchers': list(set(external_vouchers)),
                    'total_amount': 0,
                })
        logger.info(f'FAMILY PLAN: [get_data] crm_id={data["crm_id"]} site_code={data["site_code"]!r} mode_multiple_onetime={data["mode_multiple_onetime"]!r} multiple_onetime_type={data["multiple_onetime_type"]!r}')
        return data

    def post(self, request):
        data = self.get_data(request.POST, request)
        if not data['combo']:
            if data['membership'] is None:
                return HttpResponse('The package invalid', status=400)
            memberships = self.break_memberships(data['membership'])
            for key in memberships:
                if key not in PACKAGES:
                    logger.warning(f'400 wrong membership! {data["membership"]}')
                    return HttpResponse('Invalidated', status=400)  # using word Invalidated to warn hacker, no need detail
        return JsonResponse(self.handle(data))


class DiscountMultiAPI(DiscountAPI):

    def check_first_price(self, data):
        """
        check price value in data, update it if it empty
        :param data: Dictionary object (mutable)
        :return:
        """

        discount_first = self.get_first_discount_multiple_membership_info_dict(data['membership'],
                                                                               discount_code=data['discount_code'],
                                                                               currency=data['currency'])

        if data['currency'] == 'usd':
            amount_order = discount_first['usd']
        else:
            amount_order = discount_first['discount_price']
        if not data['price']:
            data['price'] = amount_order

        if abs(float(amount_order) - float(data['price'])) / float(amount_order) > 0.02:
            return False
        if amount_order:
            data['price'] = amount_order
            return discount_first['order_description']
        return False

    def get_new_price(self, discount_second, data):
        order_description, new_price = self.get_amount_second_discount(data["membership"],
                                                                       discount_second=discount_second,
                                                                       discount_code=data['discount_code'],
                                                                       currency=data['currency'],
                                                                       method=data['method'],
                                                                       )

        return new_price


class DiscountAPIPaypal(DiscountMultiAPI):
    default_currency = 'usd'

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        if is_valid:
            amt = new_price
        else:
            amt = data['price']

        amt = two_decimal_number(amt)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
            # lead_fake = self.create_lead_fake(order_no, data['name'], data['phone'], data['email'], data['lead_source'],
            #                                   data['membership'], extra_crmid= 'PAYPAL')
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        session = payment_portal.PayPalTweak.combine_info(data['membership'], data['phone'], data['email'],
                                                          data['discount_code'], data['voucher'], data['type'],
                                                          data['name'], str(amt), data["currency"], data['lead_source'])
        extra = dict(crm_id=crm_id,
                     email=data['email'],
                     membership=data['membership'],
                     name=data['name'],
                     phone=data['phone'],
                     session_token=data['session_token'],
                     user_ip=data['user_ip'],
                     discount_code=data['discount_code'],
                     voucher=data['voucher'],
                     type=data['type'],
                     currency=data['currency'],
                     lead_source=data['lead_source'],
                     amount=str(amt),
                     method='paypal',
                     country=data.get('country', ''),
                     language=data.get('language', ''))
        order_no = payment_portal.PayPalTweak.create_order_no(crm_id, session=session, data=extra)
        signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{data["membership"]}_{data["currency"]}')
        discount_code = data['discount_code']
        self.mark_using_unique_internal_voucher(data['voucher'])
        if len(data['session_token']) > 0:
            Subscription.new(crm_id=crm_id,
                             email=data['email'],
                             membership=data['membership'],
                             name=data['name'],
                             phone=data['phone'],
                             session_token=data['session_token'],
                             user_ip=data['user_ip'],
                             discount_code=data['discount_code'],
                             voucher=data['voucher'],
                             type=data['type'],
                             currency=data['currency'],
                             lead_source=data['lead_source'],
                             order_id=order_no,
                             amount=str(amt),
                             method='paypal'
                             )

        return {
            'signature': signature,
            'order_no': order_no,
            'discount_code': discount_code
        }


class DiscountAPIPaypalTaiwan(DiscountMultiAPI):
    default_currency = 'twd'
    prefix_default = 'TWTELTW'

class DiscountAPIPaypalHongkong(DiscountMultiAPI):
    default_currency = 'hkd'
    prefix_default = 'HKTELHK'

class DiscountAPIPaypalThailand(DiscountMultiAPI):
    default_currency = 'thb'
    prefix_default = 'THTEL'

class DiscountAPIPaypalBrazil(DiscountMultiAPI):
    default_currency = 'brl'
    prefix_default = 'BRTELBR'

class DiscountAPIPaypalIndo(DiscountMultiAPI):
    default_currency = 'usd'
    prefix_default = 'IDTEL'

class DiscountAPIPaypalSea(DiscountMultiAPI):
    default_currency = 'usd'

class DiscountAPIPaypalJapan(DiscountMultiAPI):
    default_currency = 'jpy'
    prefix_default = 'JPTELJP'

class DiscountAPIPaypalUS(DiscountMultiAPI):
    default_currency = 'usd'
    prefix_default = 'USTELUS'

class DiscountAPIPaypalThailandOrder(DiscountAPIPaypalThailand):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = two_decimal_number(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
        return payment_portal.generate_thailand_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )


class DiscountAPIPaypalTaiwanOrder(DiscountAPIPaypalTaiwan):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = int(new_price) # Decimal amounts are not supported for this currency. Passing a decimal amount will throw an error. (https://developer.paypal.com/api/nvp-soap/currency-codes/)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_taiwan_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )
class DiscountAPIPaypalBrazilOrder(DiscountAPIPaypalBrazil):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        paypal_order = {}
        pagseguro_order = {}

        if data['method'] == settings.PAYPAL_VIETNAM_METHOD:
            paypal_order = payment_portal.generate_brazil_paypal_params(data['crm_id'], data['membership'], new_price, data['currency'],
                                                            order_description,
                                                            data['discount_code'], data['email'], data['phone'],
                                                            data['name'],
                                                            data['type'], price_reducing_code=data['voucher'],
                                                            lead_source=data['lead_source'],
                                                            check_external_vouchers=data['check_external_vouchers'],
                                                            combo=data.get('combo'),
                                                            is_upgrade=data['is_upgrade'],
                                                            user_id=data.get('user_id', ''),
                                                            site_code=data.get('site_code', ''),
                                                            mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                            multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                            )

        if data['method'] == settings.PAGSEGURO_METHOD:
            pagseguro_order = payment_portal.generate_pagseguro_params(data['crm_id'], data['membership'], new_price, data['currency'],
                                                            order_description,
                                                            data['discount_code'], data['email'], data['phone'],
                                                            data['name'],
                                                            data['type'], price_reducing_code=data['voucher'],
                                                            lead_source=data['lead_source'],
                                                            check_external_vouchers=data['check_external_vouchers'],
                                                            combo=data.get('combo'),
                                                            is_upgrade=data['is_upgrade'],
                                                            user_id=data.get('user_id', ''),
                                                            site_code=data.get('site_code', ''),
                                                            mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                            multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                            )
        return {
            **paypal_order,
            **pagseguro_order,
        }

class DiscountAPIPaypalHongkongOrder(DiscountAPIPaypalHongkong):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = int(new_price) # Decimal amounts are not supported for this currency. Passing a decimal amount will throw an error. (https://developer.paypal.com/api/nvp-soap/currency-codes/)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_hongkong_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )

class DiscountAPIPaypalIndoOrder(DiscountAPIPaypalIndo):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        # PayPal do not support IDR currency -> used USD
        amt = two_decimal_number(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_indo_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )

class DiscountAPIPaypalSeaOrder(DiscountAPIPaypalSea):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = two_decimal_number(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_sea_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )

class DiscountAPIPaypalJapanOrder(DiscountAPIPaypalJapan):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = int(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_japan_paypal_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )

class DiscountAPIPaypalUSOrder(DiscountAPIPaypalUS):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        return payment_portal.generate_us_paypal_params(data['crm_id'], data['membership'], new_price, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             account='US',
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )


class DiscountAPI2C2PVietnam(DiscountMultiAPI):
    default_currency = 'thb'

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = two_decimal_number(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
        return payment_portal.generate_vietnam_2c2p_params(data['crm_id'], data['membership'], amt, data['currency'],
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )


class DiscountAPI2C2PIndo(DiscountMultiAPI):
    default_currency = 'idr'  # idr

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = two_decimal_number(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])
        # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
        return payment_portal.generate_indo_2c2p_params(data['crm_id'], data['membership'], amt, currency_mapping(data['currency']),
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )

class DiscountAPIAFTEE(DiscountMultiAPI):
    default_currency = 'twd'
    gen_payment_params = False

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = int(new_price)
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        self.mark_using_unique_internal_voucher(data['voucher'])

        return payment_portal.AfteeTaiwanTweak().generate_taiwan_aftee_params(data['crm_id'], data['membership'], amt, currency_mapping(data['currency']),
                                                             order_description,
                                                             data['discount_code'], data['email'], data['phone'],
                                                             data['name'],
                                                             data['type'], price_reducing_code=data['voucher'],
                                                             lead_source=data['lead_source'],
                                                             check_external_vouchers=data['check_external_vouchers'],
                                                             combo=data.get('combo'),
                                                             is_upgrade=data['is_upgrade'],
                                                             user_id=data.get('user_id', ''),
                                                             site_code=data.get('site_code', ''),
                                                             mode_multiple_onetime=data.get('mode_multiple_onetime', False),
                                                             multiple_onetime_type=data.get('multiple_onetime_type', ''),
                                                             )


class DiscountVNPay(DiscountMultiAPI):
    http_method_names = ['get', 'post']
    gen_payment_params = True
    default_currency = 'vnd'
    payment_method = settings.VNPAY_METHOD

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['method'] = self.payment_method
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        return JsonResponse(res)

    # def generate_payment_params(self, is_valid, new_price, order_description, data):
    #     amt = two_decimal_number(new_price)
    #     crm_id = data["crm_id"]
    #     if not crm_id or crm_id == 'false':  # somewhere, crm_id = false in javascript
    #         crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
    #     if data['web_tracking_lead_source']:
    #         self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
    #                                            **{key: data[key] for key in data if
    #                                               key not in ['crm_id', 'web_tracking_lead_source']})
    #     self.mark_using_unique_internal_voucher(data['voucher'])
    #     # Not support external voucher for now since the currency is differ from VND and this method is used outside VN
    #     return payment_portal.generate_vnpay_params(data['crm_id'], data['membership'], amt, data['currency'],
    #                                                 order_description,
    #                                                 data['discount_code'], data['email'], data['phone'],
    #                                                 data['name'],
    #                                                 data['type'], price_reducing_code=data['voucher'],
    #                                                 lead_source=data['lead_source'],
    #                                                 check_external_vouchers=data['check_external_vouchers'],
    #                                                 combo=data.get('combo'),
    #                                                 user_ip=data['user_ip'],
    #                                                 )


class DiscountMomoPostPaid(DiscountMultiAPI):
    http_method_names = ['get', 'post']
    gen_payment_params = True
    default_currency = 'vnd'
    payment_method = settings.MOMO_POSTPAID_METHOD

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['method'] = self.payment_method
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        return JsonResponse(res)


class DiscountAPIStripeOnetime(DiscountMultiAPI):
    default_currency = 'usd'

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        print(f'[DiscountAPIStripeOnetime] {data}')
        if is_valid:
            amt = new_price
        else:
            amt = data['price']

        amt = two_decimal_number(amt)
        crm_id = data["crm_id"]
        if not crm_id:
            logger.warning(f"crm_id empty: {data}")
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
            data["crm_id"] = crm_id
            self.create_lead_fake(crm_id, data['name'], data['phone'], data['email'], data['lead_source'],
                                  data['membership'], extra_crmid='STRIPE')
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})

        user_token = ''
        pay_with_account = data['pay_with_account']
        extra_info = {
            'token': data['session_token'],
            'pay_with_account': pay_with_account
        }

        if pay_with_account == 'true':
            msg = f"{data['session_token']} {int(time.time())}"
            base64_bytes = base64.b64encode(msg.encode('ascii'))
            user_token = base64_bytes.decode('ascii')

        json_data = {
            'discount_code': data['discount_code'],
            'crm_id': crm_id,
            'user_token': user_token
        }

        if data['order_no']:
            payment_info = payment_portal.StripeOnetimeTweak.get_user_info(data['order_no'])
            if payment_info:
                json_data['order_no'] = data['order_no']
                return json_data

        session = payment_portal.StripeOnetimeTweak.combine_info(data['membership'],
                                                                 data['phone'],
                                                                 data['email'],
                                                                 data['discount_code'],
                                                                 data['voucher'],
                                                                 data['type'],
                                                                 data['name'],
                                                                 str(amt),
                                                                 data["currency"],
                                                                 data['lead_source'],
                                                                 crm_id,
                                                                 data['device'])
        json_data['order_no'] = payment_portal.StripeOnetimeTweak.create_order_no(crm_id, session=session, data=extra_info)

        return json_data


class DiscountAPIFundiin(DiscountMultiAPI):
    payment_method = 'fundiin'

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        if 'check_external_vouchers' not in data:
            data['check_external_vouchers'] = []

        crm_id = data["crm_id"]
        if not crm_id:
            logger.warning(f"crm_id empty: {data}")
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
            data["crm_id"] = crm_id
            lead_fake = self.create_lead_fake(crm_id, data['name'], data['phone'], data['email'], data['lead_source'],
                                              data['membership'], extra_crmid='Fundiin')
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(crm_id, data['web_tracking_lead_source'],
                                               **{key: data[key] for key in data if
                                                  key not in ['crm_id', 'web_tracking_lead_source']})
        fields = ['order_id', 'crm_id', 'type', 'name', 'email', 'phone',
                  'membership', 'discount_code', 'price', 'lead_source', 'check_external_vouchers',
                  'combo', 'is_upgrade', 'user_id', 'site_code']
        obj = {key: data.get(key, ' ') for key in fields}
        obj['second_discount_code'] = data.get('voucher', '')
        if 'voucher' in obj:
            del obj['voucher']
        _amount = int(new_price) - sum([_['total_amount'] for _ in data['check_external_vouchers']])
        _amount = max(int(_amount), 0)
        obj['price'] = _amount
        obj['amount'] = new_price
        obj['actual_amount'] = _amount
        is_success, message = CreateOrder().call_fundiin_booking_api(obj)
        if is_success:
            self.mark_using_unique_internal_voucher(data['voucher'])
            self.mark_using_external_vouchers(email=data['email'], external_vouchers=data['check_external_vouchers'])
        return {
            'fundiin_success': is_success,
            'fundiin_message': message,
        }


class MomoUrlDiscount(DiscountMultiAPI):
    http_method_names = ['get']
    payment_method = 'momo'
    gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        if 'momo_url' in res:
            return JsonResponse({'pay_url': res['momo_url']})
        else:
            logger.warning(f'can not gen payment param {res}')
            raise ValueError(f'can not gen payment param {res}')


class PayooFormDiscount(DiscountMultiAPI):
    http_method_names = ['get']
    get_api = 'gen payoo params form'
    payment_method = 'payoo'
    gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        return JsonResponse(res)


class ShopeeQRCode(DiscountMultiAPI):
    http_method_names = ['get']
    get_api = 'gen shopee params qr'
    payment_method = 'shopee-qr'
    gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        if self.payment_method in res:
            obj = res[self.payment_method]
        else:
            logger.warning(f'can not gen payment param {res}')
            raise ValueError(f'can not gen payment param {res}')
        if 'actual_amount' in res:
            obj['amount'] = res['actual_amount']
        return JsonResponse(obj)


class ShopeeCode(ShopeeQRCode):
    http_method_names = ['get']
    get_api = 'gen shopee params'
    payment_method = 'shopee-mobile'
    gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist


class PayooQRCode(DiscountMultiAPI):
    http_method_names = ['get']
    get_api = 'gen payoo params qr'
    payment_method = 'qr-code'
    payment_key = 'payoo_qr'
    gen_payment_params = True  # this api always gen url even if voucher ('Non-existed code') does not exist

    def get(self, request):
        data = self.get_data(request.GET, request)
        data['crm_id'] = data['crm_id'] or request.GET.get('record_id', '')
        res = self.handle(data)
        if self.payment_key not in res:
            logger.warning(f'can not gen payment param {self.payment_method} {res}')
            raise ValueError(f'can not gen payment param {res}')
        return JsonResponse(res[self.payment_key])


class DiscountPayooQRCode(PayooQRCode):
    pass


class ChatbotPayment(DiscountAPI):
    http_method_names = ['get']
    gen_payment_params = True
    method = 'momo'

    def get_query_dict(self, request):
        search = self.get_referrer(request)
        return self.search_to_json(search)

    def get(self, request):
        messenger_user_id = request.GET.get('messenger_user_id')
        email = request.GET.get('email', '')
        email = email_validator(email)
        data = {
            'messenger_user_id': messenger_user_id,  # Thís one is key id
            'voucher': request.GET.get('voucher', ''),
            'discount_code': request.GET.get('discount_code', 'VNTEL'),
            'lead_source': 'CB_Direct',  # Default is `CB_Direct`
            'membership': request.GET.get('membership') or 'lifetime_membership',
            'price': int(request.GET.get('price', 1995000)),
            'name': str(request.GET.get('last_name', '')) + ' ' + str(request.GET.get('first_name', '')),
            'email': email,
            'phone': request.GET.get('phone_number'),
            'currency': request.GET.get('currency', 'vnd').lower(),
            'crm_id': request.GET.get('crm_id', ''),
            'lead_id': request.GET.get('crm_id', ''),  # for ChatbotLead
            'street': request.GET.get('street', ''),
            'ward': request.GET.get('ward', ''),
            'district': request.GET.get('district', ''),
            'city': request.GET.get('city', ''),
            'type': request.GET.get('type', 'LEAD'),
            'method': request.GET.get('method', self.method),
            'web_tracking_lead_source': request.GET.get('web_tracking_lead_source', 'CB_Direct'),
            'note': request.GET.get('note', '')
        }

        if not data.get('lead_id'):
            lead, created = ChatbotLead.get_or_create(**data)
        else:
            lead, created = ChatbotLead.get_or_create_with_lead(**data)
        if not created:
            data['name'] = data.get('name') or lead.name
            data['email'] = data.get('email') or lead.email
            data['phone'] = data.get('phone') or lead.phone
            data['crm_id'] = data.get('crm_id') or lead.lead_id
        else:
            _phone = data['phone']
            phone_number = check_phone(_phone)
            if not phone_number:
                return HttpResponse(json.dumps(
                    {'msg': "Wrong phone number"}), content_type='application/json', status=400)

            lead_id = zoho.create_chatbot_lead(last_name=data['name'], phone_number=phone_number, email=data['email'],
                                               package=data['membership'], amount=data['price'],
                                               ad_id='', source='', promotion='', plugin='', level='',
                                               messenger_user_id=messenger_user_id, street=data['street'],
                                               ward=data['ward'], district=data['district'], city=data['city'],
                                               note=data['note'], chat_type='Chatfuel'
                                               )

            data['crm_id'] = lead_id
            # logger.info(f"[INVESTIGATE]_3{__class__.__name__}:::: {data}")
            lead.lead_id = lead_id
            lead.save()

        json_response = self.handle(data)
        momo_url = json_response.get('momo_url')
        if momo_url:
            return redirect(momo_url)
        else:
            if json_response.get('payoo_checksum') and json_response.get('order_for_payoo'):
                body = {
                    'data': json_response.get('order_for_payoo'),
                    'checksum': json_response.get('payoo_checksum'),
                    'refer': settings.DOMAIN,
                    'restrict': 0,
                    'pm': '',
                    'bc': '',
                }
                payoo_endpoint = settings.PAYOO_API
                response = requests.post(payoo_endpoint, json=body)
                logger.info(f'payoo api {response.text}')
                if response.json()['result'] == 'success':
                    payoo_url = response.json()['order']['payment_url']
                    return redirect(payoo_url)
            if self.method == 'cod':
                try:
                    request.GET._mutable = True
                    request.GET.update({'record_id': data['crm_id']})
                    request.GET._mutable = False
                    return PaymentCOD().get(request)
                except:
                    logger.exception('Chatbot COD')
            return JsonResponse(json_response)


class ChatbotPaymentPayoo(ChatbotPayment):
    method = 'payoo'


class ChatbotPaymentCOD(ChatbotPayment):
    method = 'cod'
