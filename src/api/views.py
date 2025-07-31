import base64
import csv
import hashlib
import hmac
import json
import logging
import random
import re
from datetime import datetime
from urllib import parse
import time
import hubspot.crm as b2bcrm
import pylibmagic
import magic
import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.template import Template, RequestContext
from django.template.loader import get_template
from django.views import View
from django.utils.decorators import method_decorator
from ratelimit.decorators import ratelimit

from api.models_cache import HtmlCacheKeys
from api.models import CodID, get_model, FreeVoucherPhoneLimit
from api.models import (
    LCProvinceModel,
    LCDistrictModel, LCWardModel
)
from configuration.data import get_elsa_info
from discount.models import DiscountCode
from elsawebsite import utils
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst, PACKAGES, ORDER_DESCRIPTION
from elsawebsite.payment.vietnam_payment import BasePaymentMultiVN, MultiMembership
from elsawebsite.utils import fpt, voucher_util, payment_portal, get_country
from elsawebsite.utils import (
    send_to_fpt_cod, Shipment,
    zoho, s3, email
)
from combo.models import Combo
from elsawebsite.utils.affiliate_tracking import Affiliate
from elsawebsite.utils.throttling import real_ip
from helper import profile as pf
from third_parties.hubspot_tool import HubSpotTool, lead_source_mapper, HubspotAPI, settings as hs_settings
from third_parties.hubspot_tool.exceptions import DuplicateDataError
from influencers.models import Partnership, PartnershipNew
from elsawebsite.utils import gsheet

HUBSPOT_ACCESS_TOKEN = hs_settings.HUBSPOT_ACCESS_TOKEN
PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class BaseLandingPageView(View):
    captcha = False
    captcha_site_key = settings.GOOGLE_RECAPTCHA_V2_SITE_KEY
    captcha_secret_key = settings.GOOGLE_RECAPTCHA_V2_SECRET_KEY

    def check_captcha(self, request):
        if self.captcha:
            try:
                if 'g-recaptcha-response' in request.POST:  # form data
                    recaptcha = request.POST.get('g-recaptcha-response')
                else:
                    recaptcha = json.loads(request.body)['g-recaptcha-response']  # json data
            except Exception as e:
                recaptcha = None
            if recaptcha is None:
                return False
            user_ip = real_ip(request)
            values = {
                'secret': self.captcha_secret_key,
                'response': recaptcha,
                'remoteip': user_ip,
            }
            captcha_response = requests.post(settings.CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            return result
        return True


class SmsService(BasePaymentMultiVN):
    def check_hash(
            self,
            hash_param,
            membership_param,
            phone_param,
            content_sms):
        m = hashlib.sha256()
        m.update(bytes(phone_param, 'utf-8'))
        m.update(bytes(content_sms, 'utf-8'))
        m.update(bytes(membership_param, 'utf-8'))
        m.update(bytes("elsafpt", 'utf-8'))
        print(m.hexdigest())
        if hash_param == m.hexdigest():
            return True
        return False

    def check_membership(self, membership_param):
        if membership_param in PACKAGES:
            return True
        return False

    def check_phone(self, phone_param):
        if len(phone_param) <= 11:
            return True
        return False

    @staticmethod
    def equal(phone_sms, phone_db):
        _phone_sms = re.sub('[()\- ]', '', phone_sms)
        _phone_db = re.sub('[()\- ]', '', phone_db)
        tmp = _phone_sms[-9:]
        if tmp != _phone_db[-len(tmp):]:
            return False
        return True


class ZohoCODStageChange(SmsService):
    """
    Update sms payment status whenever Stage change
    """

    @staticmethod
    def update_by_create_api(deal_id, shipment_object=None):
        name, email, phone, membership, crm_id, stage = zoho.get_data_from_deal(deal_id)
        logger.info('ZohoCODStageChange')
        order_id = fpt.send_to_fpt_cod(name, email, phone, membership, deal_id, stage, shipment_object=shipment_object)
        if order_id:
            return order_id
        else:
            raise ValueError('create order fail, check send_to_fpt_cod')

    def update_sms(self, deal_id, payment_status):
        """
        public static function getOptionPaymentStatus(){
            return  array(
                '' => '',
                '2' => 'Hủy',
                '1' => 'Đã thanh toán',
                '0' => 'Chưa thanh toán',
            );
        }
        """
        order_id = self.get_sms_id_from_deal_id(deal_id)
        fpt.update_sms_payment_status_api(order_id, payment_status)

    @staticmethod
    def get_sms_id_from_deal_id(deal_id):
        t = None
        try:
            # Method 1: get from shipment table
            t = Shipment.objects.get(dhl_id="VNBWA" + deal_id)
            if not t.fpt_sms_order_id:
                logger.warning(f'sms not bind with shipment {deal_id}')
                raise ValueError(f'sms not bind with shipment {deal_id}')
            return t.fpt_sms_order_id
        except:
            # Method 2: using sms api
            return ZohoCODStageChange.update_by_create_api(deal_id, shipment_object=t)

    @pf.run_async_in_thread
    def postback_lost(self, deal_id):
        deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        if deal_info:
            name, deal_email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
            lead_source, amount, currency, _vl, lead_id, discount_code = zoho.extract_deal_info_for_tracking(deal_info)
            web_tracking_lead_source = ''
            if lead_id:
                web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
            Affiliate.crm_postback_lost(lead_source, lead_id, web_tracking_lead_source=web_tracking_lead_source,
                                        membership=membership, price=amount, reason="")

    def post(self, request):
        token_hook = request.POST.get('Token-Hook', '')
        amount = request.POST.get('deal_selling_price', '')
        deal_id = request.POST.get('deal_id', '')
        package_sold = request.POST.get('deal_package_sold', '')
        stage = request.POST.get('deal_stage', '')
        voucher_code = request.POST.get("voucher_code", None)

        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)
        try:
            if stage == 'Proposal/Price Quote':
                # If the stage of a deal on CRM changes from failed delivery to proposal,
                # the payment status on SMS system must change from “huy” to “chua thanh toan” immediately
                self.update_sms(deal_id, 0)
            elif stage in ['Failed Delivery', "Closed Lost"]:
                # Once the stage of a deal on CRM changes from proposal to failed delivery,
                # the payment status on SMS system must change from “chua thanh toan” to “huy” immediately.
                # and all the process of sending voucher code will run as usual.
                self.update_sms(deal_id, 2)
                # self.postback_lost(deal_id)
            elif stage == "Closed Won" and voucher_code and voucher_code.strip != "":
                self.update_sms(deal_id, 1)

        except:
            logger.exception(f'ZohoCODStageChange {request.POST}')
        return HttpResponse(json.dumps({'status': 200}), content_type='application/json', status=200)


class FPTGetCode(ZohoCODStageChange):
    def get_voucher(self, crm_id):
        try:
            _ = CodID.objects.get(id=crm_id)
            return _.voucher_code, _.phone
        except:
            return None, None

    def save_voucher(self, crm_id, voucher, phone):
        CodID.update_or_create(id=crm_id, voucher_code=voucher, phone=phone)

    def post(self, request):
        data = json.loads(request.body.decode('utf-8'))
        content_sms = data["content_sms"]
        hash_param = data["hash"]
        phone_param = data["phone"]
        membership_param = data["membership"]
        try:
            deal_id = data["deal_id"]
        except Exception as e:
            logger.exception(f'{phone_param} COD SMS getcode missing deal_id')
            return HttpResponse(json.dumps(
                {'msg': 'missing deal'}), content_type='application/json', status=400)

        if not self.check_hash(
                hash_param,
                membership_param,
                phone_param,
                content_sms):
            logger.warning(f'{phone_param} invalid hash')
            return HttpResponse(json.dumps(
                {"msg": "invalid hash"}), content_type='application/json', status=403)

        if not self.check_phone(phone_param):
            logger.warning(f'{phone_param} phone must be 10 digits')
            return HttpResponse(json.dumps(
                {"msg": "phone must be 10 digits"}), content_type='application/json', status=400)

        voucher, phone = self.get_voucher(deal_id)
        if voucher and phone and self.equal(phone_param, phone):
            return HttpResponse(json.dumps(
                {'voucher': voucher}), content_type='application/json', status=200)
        # subprefix = ''
        # if membership_param == 'lifetime_membership':
        #     subprefix = 'LI'

        # elif membership_param == 'one_year_credit':
        #     subprefix = '1Y'

        # elif membership_param == 'six_months_credit':
        #     subprefix = '6M'

        # elif membership_param == 'three_months_credit':
        #     subprefix = '3M'

        # elif membership_param == 'one_month_credit':
        #     subprefix = '1M'

        # elif membership_param == 'two_years_credit':
        #     subprefix = '2Y'

        # prefix = 'TELVI01%s' % subprefix
        prefix = 'VNTEL'
        quantity = 1
        # discount_percent = discount[membership_param]
        discount_percent = 0
        # discount_code = prefix
        data = zoho.get_amount_from_deal(deal_id)
        # TODO: call zoho api can fail -> retry 3 times?
        if data:
            code, amount, name, c_email, phone, membership, crm_id, stage, discount_code, lead_source, *args = data
        else:
            logger.warning(f"Can't get deal by deal_id: {deal_id}")
            return HttpResponse(json.dumps(
                {'msg': 'deal error'}), content_type='application/json', status=400)
        discount_code = discount_code or prefix
        # if not self.equal(phone, phone_param):
        #     logger.warning(f"{phone_param} from sms != phone on CRM: {phone}")
        #     return HttpResponse(json.dumps(
        #         {'msg': 'incorrect phone'}), content_type='application/json', status=400)
        if code and code != 'None':
            self.save_voucher(deal_id, code, phone_param)
            return HttpResponse(json.dumps(
                {'voucher': code}), content_type='application/json', status=200)
        try:
            amt = float(amount)
        except:
            logger.warning(f'{phone_param} crm amount error {amount}')
            return HttpResponse(json.dumps(
                {'msg': 'amount error'}), content_type='application/json', status=400)
        # TODO: fix sms server to work with multiple package
        # if membership != membership_param:
        #     logger.warning(f"{phone_param} membership from sms: {membership_param} != membership on CRM: {membership}")
        #     return HttpResponse(json.dumps(
        #         {'msg': 'membership error'}), content_type='application/json', status=400)
        # if not self.equal(phone, phone_param):
        #     logger.warning(f"{phone_param} from sms != phone on CRM: {phone}")
        #     return HttpResponse(json.dumps(
        #         {'msg': 'incorrect phone'}), content_type='application/json', status=400)
        amt = self.convert_to_usd(amt, 'vnd')
        memberships = self.break_memberships(membership)
        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, method='cod')
        if sum(memberships.values()) > 1:
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True)
        else:
            voucher_list = self.list_from_dict(voucher_dict)

        self.retrieve_external_code(discount_code, lead_source, membership, f'sms_{deal_id}')
        currency = 'vnd'
        multi_membership = MultiMembership()
        # this logic is not really correct in case multiple + BOGO: bonus vouchers can join the normal membership
        # TODO: UPDATE
        package_dict = multi_membership.get_package_dict(membership=membership,
                                                         discount_code=discount_code,
                                                         currency=currency,
                                                         price_reducing_code='',
                                                         voucher_dict=voucher_dict,
                                                         external_vouchers=[],
                                                         )
        for name in self.external_codes:
            package_dict[name] = {
                'quantity': 1,
                'price': 0,
                'amount': 0,
                'currency': 'vnd',
                'vouchers': self.external_codes[name],
                'usd': 0,
                'usd_ratio': 1,
                'product_type': 'EXTERNAL_CODES'
            }

        dynamo_voucher_list = []
        voucher_list_and_external_code = []
        for v in voucher_list:
            dynamo_voucher_list.append(v)
            voucher_list_and_external_code.append(v)
        for _membership, _list in self.external_codes.items():
            dynamo_voucher_list += [f'{code}|||{_membership}' for code in _list]
            voucher_list_and_external_code += [f'{code} ({_membership.replace("_", "")})' for code in _list]
        voucher_util.post_to_dynamodb(f'sms_{deal_id}', discount_percent, dynamo_voucher_list, c_email,
                                      str(discount_code),
                                      str(membership), package_dict=package_dict)
        voucher = ', '.join(voucher_list_and_external_code)
        logger.info(f'deal {deal_id} phone {phone} get voucher {voucher}')
        self.save_voucher(deal_id, voucher, phone_param)
        self.send_email(name, email, voucher_list, discount_code, 'VN',
                        **self.external_codes,
                        membership=membership,
                        package_name=ORDER_DESCRIPTION.get('vi', {}).get(membership, membership),
                        product_types=self.get_product_types(package_dict)
                        )
        self.deal_cod_close_won(deal_id, voucher_list_and_external_code, data, auto=True)
        # Deal COD only closed manually
        zoho.update_deal_on_zoho(deal_id, voucher_list_and_external_code, method='cod')
        return HttpResponse(json.dumps(
            {'voucher': voucher}), content_type='application/json', status=200)

    @pf.run_async_in_thread
    def deal_cod_close_won(self, deal_id, voucher_list=[], data={}, auto=False):
        try:
            deal_info = zoho.get_deal_from_deal_zoho(deal_id)
            if deal_info:
                # discount_code = 'TELVI'
                name, deal_email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
                lead_source, amount, currency, _vl, lead_id, discount_code = zoho.extract_deal_info_for_tracking(deal_info)
                cod_partner = deal_info['Delivery_Partners']
                if not voucher_list:
                    voucher_list = _vl
                if not voucher_list:
                    return
                if not auto:
                    self.update_sms(deal_id, 1)
                web_tracking_lead_source = ''
                if lead_id:
                    web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
                ratio, usd_amount = self.ratio_convert_to_usd(amount, currency.lower())
                self.save_payment(crm_id, lead_source, 'cod',
                                  user_info={'name': name, 'email': deal_email, 'phone': phone,
                                             'type': 'DEAL', 'country': 'VN', 'cod_partner': cod_partner},
                                  payment_info={'data': data},
                                  discount_info={'voucher': voucher_list, 'membership': membership,
                                                 'external_codes': self.external_codes,
                                                 'amount': amount,
                                                 'currency': currency,
                                                 'usd': usd_amount,
                                                 'usd_ratio': ratio,
                                                 'discount_code': discount_code,
                                                 'price_reducing_code': '',
                                                 'vnd': amount},
                                  campaign_info={'web_tracking_lead_source': web_tracking_lead_source,
                                                 'lead_id': lead_id,
                                                 })
        except Exception as e:
            logger.exception('deal_cod_close_won')


class WebhookZoho(FPTGetCode):

    def post(self, request):
        """
        Hook on Deal Stage change (Won/Lost)
        """
        token_hook = request.POST.get('Token-Hook', '')
        amount = request.POST.get('amount', '')
        deal_id = request.POST.get('deal_id', '')
        package_sold = request.POST.get('package_sold', '')
        payment_method = request.POST.get('payment_method', '')
        phone = request.POST.get('phone', '')
        deal_name = request.POST.get('deal_name', '')
        email = request.POST.get('email', '')
        stage = request.POST.get('stage', '')

        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)
        if payment_method != 'COD':
            return HttpResponse(json.dumps(
                {'msg': "Payment method must be COD"}), content_type='application/json', status=400)
        # memberships = MultiMembership.break_memberships(package_sold)
        # for package_sold in memberships:
        #     membership = zoho.package_sold_to_membership(package_sold)
        #     # bundle of packages -> multiple sms orders???
        #    for i in range(int(memberships[package_sold])):
        #        send_to_fpt_cod(deal_name, email, phone, membership, deal_id, stage)
        # discuss 1 order or multiple order -> Working: 1 order
        deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        # membership = zoho.package_sold_to_membership(package_sold, allow_multiple_package=False)
        try:
            membership = zoho.get_membership(deal_info)
        except Exception as e:
            raise ValueError(f'get_membership error {e} {deal_info}')
        if stage.lower() == 'closed won':
            self.deal_cod_close_won(deal_id)
        if stage.lower() == 'closed lost':
            self.postback_lost(deal_id)
            return HttpResponse(json.dumps(
                {'message': "ignored"}), content_type='application/json', status=200)
        # TODO: bundle of packages ???
        send_to_fpt_cod(deal_name, email, phone, membership, deal_id, stage)  # create new sms order
        # (if deal id existed -> ko lam gi)

        return HttpResponse(json.dumps(
            {'message': "saved to sms"}), content_type='application/json', status=200)


class SMSFreeCode(SmsService):

    @staticmethod
    def get_model(sms_code):
        return get_model(sms_code[:-8])

    @staticmethod
    def equal(phone_sms, phone_db):
        tmp = phone_sms[-9:]
        if tmp != phone_db[-len(tmp):]:
            return False
        return True

    def get_info(self, sms_code, phone):
        model = self.get_model(sms_code)
        _ = model.get(sms_code)
        if not _:
            raise ValueError('Invalid: Bad code')
        if not self.equal(_.phone, phone):
            raise ValueError('Invalid: phone is not match')

        return _

    @staticmethod
    def return_log(data, msg, status):
        logger.warning(f'SMSFreeCode fail case: data: {data} reason: {msg}')
        return HttpResponse(json.dumps(
            {"msg": msg}), content_type='application/json', status=status)

    def post(self, request):
        logger.info(f'SMSFreeCode: {request.body}')
        try:
            data = json.loads(request.body)
            content_sms = data["content_sms"].lower()
            hash_param = data["hash"]
            phone_param = data["phone"]
            # membership_param = data.get("membership", 'three_months_credit')
            membership_param = 'three_months_credit'

            if not self.check_hash(
                    hash_param,
                    membership_param,
                    phone_param,
                    data["content_sms"]):
                # return HttpResponse(json.dumps(
                #     {"msg": "invalid hash"}), content_type='application/json', status=403)
                return self.return_log(data, "invalid hash", 403)

            if not self.check_membership(membership_param):
                # return HttpResponse(json.dumps(
                #     {"msg": "invalid membership"}), content_type='application/json', status=400)
                return self.return_log(data, "invalid membership", 400)

            if not self.check_phone(phone_param):
                # return HttpResponse(json.dumps(
                #     {"msg": "phone too long"}), content_type='application/json', status=400)
                return self.return_log(data, "phone too long", 400)

            user = self.get_info(content_sms, phone_param)
            if user.quantity >= 1:
                vouchers = user.voucher.split(', ')
                voucher = vouchers[-1] if len(vouchers) > 0 else ''
                return HttpResponse(json.dumps(
                    {'voucher': voucher}), content_type='application/json', status=200)
            # if not user.still_effective():
            #     # return HttpResponse(json.dumps(
            #     #     {"msg": "expired"}), content_type='application/json', status=400)
            #     return self.return_log(data, "expired", 400)

            model = self.get_model(content_sms)
            voucher = model.get_phone_voucher(user.phone)
            if voucher:
                return HttpResponse(json.dumps(
                    {'voucher': voucher}), content_type='application/json', status=200)

            voucher_list = self.free_voucher(membership_param, prefix=content_sms[:-8].upper())
            try:
                self.send_email(user.name, user.email, voucher_list, 'COVID SUPPORT', 'VN')
            except:
                logger.exception(f"Send email error {(user.name, user.email, voucher_list, 'COVID SUPPORT', 'VN')}")
            user.save_voucher(voucher_list[0])
            return HttpResponse(json.dumps(
                {'voucher': voucher_list[0]}), content_type='application/json', status=200)
        except Exception as e:
            logger.exception('SMSFreeCode')
            # return HttpResponse(json.dumps(
            #     {"msg": str(e)}), content_type='application/json', status=400)
            return self.return_log(request.body, str(e), 400)


class LocationProvinceView(View):
    def get_provinces(self, country):
        list_province = LCProvinceModel.objects.filter(country_code=country)
        data = []
        for province in list_province:
            data.append({
                'id': province.id,
                'text': province.province_name
            })
        districts = LocationDistrictView().get_districts(country, data[0]['id'])
        wards = LocationWardView().get_wards(country, data[0]['id'], districts[0]['id'])
        return {
            'provinces': data,
            'districts': districts,
            'wards': wards,
        }

    def get(self, request):
        country = request.GET.get('country', 'VN')
        search = request.GET.get('search', '')
        list_province = LCProvinceModel.objects.filter(country_code=country)
        if search != '':
            list_province = list_province.filter(province_name__contains=search)

        if len(list_province) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for province in list_province:
            data.append({
                'id': province.id,
                'text': province.province_name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LocationDistrictView(View):
    def get_districts(self, country, province):
        list_district = LCDistrictModel.objects.filter(
            country_code=country,
            province_id=province
        )
        data = []
        for district in list_district:
            data.append({
                'id': district.id,
                'text': district.district_name
            })
        return data

    def get(self, request):
        country = request.GET.get('country', 'VN')
        province = request.GET.get('province', '1')
        search = request.GET.get('search', '')
        list_district = LCDistrictModel.objects.filter(
            country_code=country,
            province_id=province
        )
        if search != '':
            list_district = list_district.filter(district_name__contains=search)

        if len(list_district) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for district in list_district:
            data.append({
                'id': district.id,
                'text': district.district_name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LocationWardView(View):
    def get_wards(self, country, province, district):
        list_ward = LCWardModel.objects.filter(
            country_code=country,
            province_id=province,
            district_id=district
        )
        data = []
        for ward in list_ward:
            data.append({
                'id': ward.id,
                'text': ward.commune_name
            })
        return data

    def get(self, request):
        country = request.GET.get('country', 'VN')
        province = request.GET.get('province', '1')
        district = request.GET.get('district', '1')
        search = request.GET.get('search', '')
        list_ward = LCWardModel.objects.filter(
            country_code=country,
            province_id=province,
            district_id=district
        )
        if search != '':
            list_ward = list_ward.filter(commune_name__contains=search)

        if len(list_ward) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for ward in list_ward:
            data.append({
                'id': ward.id,
                'text': ward.commune_name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LandingPageB2BView(BaseLandingPageView):
    email_template_folder = 'emails/elsa-b2b'
    receiver_email = "b2bsupport@elsanow.io"
    channel_partner_mails = ["quynh.luu@elsanow.io", "duc.tran@elsanow.io"]
    if settings.ELSA_STAGE in ('development', 'staging'):
        receiver_email = "staging-b2bsupport@elsanow.io"
    email_subject = "New MQL from B2B landing page"
    duplicate_email_subject = "[duplicate contact] New MQL from B2B landing page"
    base_hubspot_company_url = "https://app.hubspot.com/contacts/7353637/company/{}/"
    base_hubspot_contact_url = "https://app.hubspot.com/contacts/7353637/contact/{}/"

    def get_referrer(self, request):
        url = request.META.get('HTTP_REFERER', '')
        return url

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    # @method_decorator(ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def post(self, request):
        request_data = request.body
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')
        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        logger.info(f"Hubspot DEBUG: {json_data}")  # This line is used for debugging in the PROD invironment

        contact_email = json_data.get("email")
        name = json_data.get("name", None)
        firstname = json_data.get("firstname")
        lastname = json_data.get("lastname")
        if not name:
            name = firstname + " " + lastname

        organization_name = json_data.get("organization_name")
        phone_number = json_data.get("phone_number") or json_data.get("phone")

        if not contact_email or not name or not organization_name or not phone_number:
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", \"organization_name\", or \"phone_number\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        country = json_data.get('country', '')
        job_title = json_data.get("job_title") or 'optional'
        note = json_data.get("note") or ''
        expected_number_of_learner = json_data.get('expected_number_of_learner', 0)
        company_size = json_data.get('organization_size', '')
        portal_type = json_data.get('type', 'Business')

        # request demo form
        type_of_contact = json_data.get("type_of_contact", "")
        job_function = json_data.get("job_function", "")
        number_of_accounts = json_data.get("number_of_accounts", 0)
        number_of_students = json_data.get("number_of_students", "")
        number_of_employees = json_data.get("number_of_employees", "")
        number_of_learners = json_data.get("number_of_learners", "")
        type_account = json_data.get("type_account", "")
        need = json_data.get("need", "")
        industry = json_data.get("industry", "")

        promotion_package = json_data.get("promotion_package", "")
        _lead_source = json_data.get("lead_source", "Landing pages")  # set default to Landing pages if null
        lead_source = lead_source_mapper(_lead_source)
        sub_lead_source = json_data.get("sub_lead_source", "")
        website_url = json_data.get("website_url")
        fanpage_url = json_data.get("fanpage_url")
        distributor_experience = json_data.get("distributor_experience")
        calls_to_action = json_data.get("calls_to_action", "")

        if number_of_accounts:
            message = str(number_of_accounts) + ". " + type_account + ". " + note
        else:
            message = note

        # ads params
        search = json_data.get('search', self.get_referrer(request))
        query_dict = self.search_to_json(search)
        ads_params = ["utm_source",
                      "utm_medium",
                      "utm_campaign",
                      "utm_content",
                      "utm_term"]
        ads_kwargs = {key: query_dict.get(key, "") for key in ads_params}
        if ads_kwargs["utm_source"] == "":
            ads_kwargs["utm_source"] = json_data.get("utm_source", "")
        hubspot_tool = HubSpotTool()
        company_obj = None

        company_kwargs = {
            "expected_number_of_learner": expected_number_of_learner,
            "numberofemployees": number_of_employees,
        }

        contact_kwargs = {
            "type_of_contact": type_of_contact,
            "job_function": job_function,
            "website": website_url,
            "fanpage_url": fanpage_url,
            "distributor_experience": distributor_experience,
            "need": need,
            "industry": industry,
            "company_size": company_size,
            "calls_to_action": calls_to_action,
            "number_of_employees": number_of_employees,
            "number_of_students": number_of_students,
            "number_of_learners": number_of_learners,
        }

        # new fields
        code = json_data.get("code", "")
        if code:
            company_kwargs['code'] = code
            contact_kwargs['code'] = code

        cross_object = {
            "country_dropdown": country,
            "promotion_package": promotion_package,
            "lead_source": lead_source,
            "sub_lead_source": sub_lead_source
        }

        # search email/phone_number before create new hubspot contact object
        contact_id = hubspot_tool.get_contact_id(email=contact_email, phone_number=phone_number)

        if not contact_id:
            # In case the contact does not exist
            logger.info(f"Hubspot lead with informations: email: {contact_email}, phone: {phone_number}," f"{ads_kwargs}, {cross_object}")
            company_obj, json_resp = self.hubspot_new_company_and_contact(hubspot_tool=hubspot_tool, company_name=organization_name, client_email=contact_email, client_full_name=name, client_phone_number=phone_number, job_title=job_title, message=message, ads_kwargs=ads_kwargs, company_kwargs=company_kwargs, contact_kwargs=contact_kwargs, cross_object=cross_object)

            if json_resp is not None:
                return HttpResponse(status=400, content=json.dumps(json_resp))

            if ads_kwargs["utm_source"] == "channel_partner":
                self.send_email_to_b2bsupport(self.channel_partner_mails, portal_type, organization_name, name, expected_number_of_learner, company_size, job_title, contact_email, country, phone_number, message, type_of_contact, lead_source, promotion_package, job_function, website_url, fanpage_url, distributor_experience, contact_id, "", need=need, industry=industry)

            country_locale = 'Global'
            mail_subject = "Request Confirmation - Your ELSA demo is on its way!"
            if "japan" in country.lower() or phone_number.startswith("81"):
                country_locale = "Japan"
                mail_subject = "この度は、ELSA Speakにお問い合わせを頂きありがとうございます"

            self.send_email_to_client(contact_name=name, contact_email=contact_email, subject=mail_subject, country=country_locale)
            """
            # TODO: remove
            plaintext = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-en.txt')
            htmly = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-en.html')
            email_fill_dict = {
                "contact_name": name,
            }
            text_content = plaintext.render(email_fill_dict)
            html_content = htmly.render(email_fill_dict)
            email.send_mail_v3_async(
                to_addrs=[contact_email], subject="Request Confirmation - Your ELSA demo is on its way!",
                text_body=text_content, html_body=html_content
            )
            """
        else:
            # In case the contact already exist
            if ads_kwargs["utm_source"] == "channel_partner":
                self.send_email_to_b2bsupport(self.channel_partner_mails, portal_type, organization_name, name, expected_number_of_learner, company_size, job_title, contact_email, country, phone_number, message, type_of_contact, lead_source, promotion_package, job_function, website_url, fanpage_url, distributor_experience, contact_id='', company_id='', _type="Duplicated", need=need, industry=industry)
            if lead_source == "Website / Landing page" and sub_lead_source == "business":
                to_emails = ["han.vo@elsanow.io", "thuytrang.nguyen@elsanow.io"]
                self.send_email_to_b2bsupport(to_emails, portal_type, organization_name, name, expected_number_of_learner, company_size, job_title, contact_email, country, phone_number, message, type_of_contact, lead_source, promotion_package, job_function, website_url, fanpage_url, distributor_experience, contact_id='', company_id='', _type="Duplicated", need=need, industry=industry)

            json_resp = {
                "success": False,
                "msg": "Contact already exists"
            }

            return HttpResponse(status=400, content=json.dumps(json_resp))

        json_resp = {
            "success": True
        }
        return HttpResponse(status=200, content=json.dumps(json_resp))

    def send_email_to_b2bsupport(self, to_emails, portal_type, organization_name, name, expected_number_of_learner,
                                 company_size, job_title, contact_email, country, phone_number, message,
                                 type_of_contact, lead_source, promotion_package, job_function, website_url,
                                 fanpage_url, distributor_experience, contact_id,
                                 company_id='', _type="New", need='', industry=''):
        plaintext = get_template(f'{self.email_template_folder}/b2b-created-notify-en.txt')
        htmly = get_template(f'{self.email_template_folder}/b2b-created-notify-en.html')
        # comany_obj_id = company_obj.id
        submitted_time = datetime.utcnow()
        email_fill_dict = {
            "portal_type": portal_type,
            "submission_datetime_str": submitted_time.strftime("%b %d, %Y - %H:%M %p UTC"),
            "company_name": organization_name,
            "contact_name": name,
            "expected_number_of_learner": expected_number_of_learner,
            "company_size": company_size,
            "job_title": job_title,
            "contact_email": contact_email,
            "country": country,
            "contact_phone_number": phone_number,
            "note": message,
            "type_of_contact": type_of_contact,
            "lead_source": lead_source,
            "promotion_package": promotion_package,
            "job_function": job_function,
            "website_url": website_url,
            "fanpage_url": fanpage_url,
            "distributor_experience": distributor_experience,
            "need": need,
            "industry": industry,
            "contact_hubspot_url": self.base_hubspot_contact_url.format(contact_id),
            "company_hubspot_url": "" #self.base_hubspot_company_url.format(company_id),
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        subject = self.email_subject if _type == "New" else self.duplicate_email_subject
        email.send_mail_v3_async(
            to_addrs=to_emails, subject=subject, text_body=text_content,
            html_body=html_content
        )

    def send_email_to_client(self, contact_name: str, contact_email: str, subject: str, country=''):
        if country == 'Japan':
            plaintext = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-ja.txt')
            htmly = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-ja.html')
        else:
            plaintext = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-en.txt')
            htmly = get_template(f'{self.email_template_folder}/b2b-book-demo-confirm-en.html')
        email_fill_dict = {
            "contact_name": contact_name,
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        email.send_mail_v3_async(
            to_addrs=[contact_email], subject=subject,
            text_body=text_content, html_body=html_content, cc_to_b2bsupport=False
        )

    def post_to_gsheet_hubspot(self, *args, **kwargs):
        gsheet.post_to_gsheet_hubspot(*args, **kwargs)

    def hubspot_new_company_and_contact(self, hubspot_tool, company_name, client_email, client_full_name, client_phone_number, job_title,
                                        message, ads_kwargs={}, company_kwargs={}, contact_kwargs={}, cross_object={}):
        try:
            company_obj = hubspot_tool.create_new_company_and_contact(
                company_name=company_name,
                client_email=client_email,
                client_full_name=client_full_name,
                client_phone_number=client_phone_number,
                job_title=job_title,
                message=message,
                ads_kwargs=ads_kwargs,
                company_kwargs=company_kwargs,
                contact_kwargs=contact_kwargs,
                cross_object=cross_object,
            )
            return company_obj, None
        except DuplicateDataError as e:
            json_resp = {
                "success": False,
                "error_code": "DUPLICATE_COMPANY",
                "msg": str(e)
            }
            return None, json_resp
        except (b2bcrm.contacts.exceptions.ApiException, b2bcrm.companies.exceptions.ApiException) as ee:
            logger.exception('hubspot error')
            try:
                if cross_object["lead_source"] != "GoogleSEM":
                    self.post_to_gsheet_hubspot(company_name=company_name,
                        client_email=client_email,
                        client_full_name=client_full_name,
                        client_phone_number=client_phone_number,
                        job_title=job_title,
                        message=message,
                        ads_kwargs=ads_kwargs,
                        company_kwargs=company_kwargs,
                        contact_kwargs=contact_kwargs,
                        cross_object=cross_object)
                _ = json.loads(ee.body)
            except:
                raise ee
            if _.get('category'):
                json_resp = {
                    "success": False,
                    "error_code": _.get('category'),
                    "msg": _.get('message')
                }
                return None, json_resp
            else:
                raise ee


class HubspotAddNewContact(LandingPageB2BView):
    def post(self, request):
        request_data = request.body
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')

        contact_email = json_data.get('email')
        name = json_data.get('name', '')
        organization_name = json_data.get('organization_name', '')
        number_of_learners = json_data.get('number_of_learners', '')
        number_of_employees = json_data.get('number_of_employees', '')
        number_of_students = json_data.get('number_of_students', '')
        company_size = json_data.get('organization_size', '')
        phone_number = json_data.get('phone')
        country = json_data.get('country', '')
        job_title = json_data.get('job_title') or 'optional'
        note = json_data.get('note') or ''
        need = json_data.get('need') or ''
        _lead_source = json_data.get("lead_source", "Landing pages")
        lead_source = lead_source_mapper(_lead_source)
        sub_lead_source = json_data.get("sub_lead_source", "")

        # ads params
        search = json_data.get('search', self.get_referrer(request))
        query_dict = self.search_to_json(search)
        ads_params = ['utm_source',
                      'utm_medium',
                      'utm_campaign',
                      'utm_content',
                      'utm_term']
        ads_kwargs = {key: query_dict.get(key, '') for key in ads_params}
        if ads_kwargs['utm_source'] == '':
            ads_kwargs['utm_source'] = json_data.get('utm_source', '')

        contact_kwargs = {
            "need": need,
            "company_size": company_size,
            "number_of_learners": number_of_learners,
            "number_of_employees": number_of_employees,
            "number_of_students": number_of_students
        }

        cross_object = {
            "country_dropdown": country,
            "lead_source": lead_source,
            "sub_lead_source": sub_lead_source
        }

        hubspotAPI = HubspotAPI()
        contact_id = hubspotAPI.get_contact_id(contact_email)
        if contact_id is None:
            try:
                contact = hubspotAPI.create_new_contact(company_name=organization_name, client_email=contact_email, client_full_name=name, client_phone_number=phone_number, job_title=job_title, message=note, ads_kwargs=ads_kwargs, contact_kwargs=contact_kwargs, cross_object=cross_object)
                country_locale = 'Global'
                mail_subject = "Request Confirmation - Your ELSA demo is on its way!"
                if "japan" in country.lower() or phone_number.startswith("81"):
                    country_locale = "Japan"
                    mail_subject = "この度は、ELSA Speakにお問い合わせを頂きありがとうございます"

                self.send_email_to_client(contact_name=name, contact_email=contact_email, subject=mail_subject, country=country_locale)
                return HttpResponse(content=json.dumps({"success": True, "msg": "Contact added"}))
            except Exception as e:
                logger.exception(e)
                return HttpResponse(status=400, content=json.dumps({"success": False, "msg": "Property values were not valid"}))
        else:
            json_resp = {
                "success": False,
                "msg": "Contact already exists"
            }

            return HttpResponse(status=400, content=json.dumps(json_resp))


class ConvertLeadAPI(View):
    def get(self, request):
        with open('log_data.csv', mode='r') as file:
            csv_reader = csv.reader(file, delimiter=';')
            crm_client = zoho.crm_client_handler(refresh=True)
            next(csv_reader, None)
            for row in csv_reader:
                record_id = row[1]
                data_update_lead = {"data": [{"Submit_Deal": True, "Payment_method": row[5]}]}
                zoho.crm_update_record(record_id=record_id, data=data_update_lead, module="LEAD")
                time.sleep(1)
                # date_str = row[0]  # e.g., '2025-07-29'
                # closing_date = datetime.strptime(date_str, '%Y-%m-%d').date()
                data = {
                    "data": [
                        {
                            "overwrite": True,
                            "notify_lead_owner": True,
                            "Deals": {
                                "Deal_Name": row[7],
                                "Email": row[4],
                                "Closing_Date": row[0],
                                "voucher_code": str(row[2]),
                                "Code": str(row[2]),
                                "Pipeline": "Standard (Standard)",
                                "Stage": 'Closed Won',
                            }
                        }
                    ]
                }
                deal_id = None
                try:
                    response = crm_client.LEADS.convert_lead(record_id=record_id, data=data)
                    deal_id = json.loads(response.text)['data'][0]['details']['Deals']['id']
                    logger.info(f"convert_lead_to_deal for {record_id}, response code: {response.status_code}")
                except Exception as e:
                    logger.exception(f"Error converting lead {record_id} to deal: {e}")
                    return HttpResponse(status=500, content=f"Error converting lead {record_id} to deal: {str(e)}")
                time.sleep(1)
                data_update = {
                    "data": [
                        {
                            "Country_Amount": row[6],
                            "Invoice_ID": row[3],
                        }
                    ]
                }
                if deal_id:
                    try:
                        response = zoho.crm_update_record(record_id=deal_id, data=data_update, module="DEAL")
                        logger.info(f"Updated deal Success")
                    except Exception as e:
                        logger.exception(f"Error in update deal: {e}")
                        return HttpResponse(status=500, content=f"Error: {str(e)}")
            return HttpResponse(status=200, content="OK")

class ShopeePayStatus(View):
    def get(self, request):
        order_no = request.GET.get('order_no', '')
        amount = request.GET.get('amount', 0)
        method = request.GET.get('method', 'qr')
        res = payment_portal.get_shopee_pay_status(order_no, amount, method)
        return HttpResponse(json.dumps(res), content_type='application/json', status=200)


class PartnerRegistryNew(View):
    email_template_folder = 'emails/affiliates'
    receiver_email = "affiliates@elsanow.io"
    email_subject = "Greetings from ELSA! We’ve got your application"
    duplicate_email_subject = "[duplicate contact] New MQL from Channel Partner page"


    def get_referrer(self, request):
        url = request.META.get('HTTP_REFERER', '')
        return url

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    def create_partnership(self, data, resp):
        partner = PartnershipNew(
            first_name=data.get("firstname"),
            last_name=data.get("lastname"),
            email=data.get("email"),
            contact=data.get("contact"),
            contact_type=data.get("contact_type"),
            company_name=data.get("company_name"),
            how_you_promote=data.get("how_you_promote") or '...',
            social_media_link=data.get("social_media_link"),
            website_link=data.get("website_link"),
            country=data.get("country"),
            why_elsa=data.get("why_elsa") or '...',
            publisher_already=data.get("publisher_already") or 'No',
            comments=data.get("comments") or '...',
            hubspot_resp=json.dumps(resp)
        )
        partner.save()

    def post(self, request):
        request_data = request.body
        json_data = None
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')

        logger.info(f"Hubspot DEBUG: {json_data}")  # This line is used for debugging in the PROD invironment
        contact_email = json_data.get("email")
        name = json_data.get("name", None)
        firstname = json_data.get("firstname")
        lastname = json_data.get("lastname")
        if not name:
            name = firstname + " " + lastname

        company_name = json_data.get("company_name")

        if not contact_email or not name or not company_name:
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", \"company_name\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        contact=json_data.get("contact")
        contact_type=json_data.get("contact_type")
        how_you_promote=json_data.get("how_you_promote") or '...'
        social_media_link=json_data.get("social_media_link")
        website_link=json_data.get("website_link")
        country=json_data.get("country")
        why_elsa=json_data.get("why_elsa") or '...'
        publisher_already=json_data.get("publisher_already") or 'No'
        comments=json_data.get("comments") or '...'
        # portal_type = json_data.get('type', 'Partnerships')


        # promotion_package = json_data.get("promotion_package", "")
        # _lead_source = json_data.get("lead_source", "Landing pages")  # set default to Landing pages if null
        # lead_source = lead_source_mapper(_lead_source)
        # sub_lead_source = json_data.get("sub_lead_source", "")
        # website_url = json_data.get("website_url")
        # fanpage_url = json_data.get("fanpage_url")
        # distributor_experience = json_data.get("distributor_experience")


        # ads params
        referrer = self.get_referrer(request)
        search = json_data.get('search', referrer)
        query_dict = self.search_to_json(search)
        self.create_partnership(json_data, {**query_dict, 'referrer': referrer, 'api_version': 'v2'})
        self.send_email_to_b2bsupport(name, contact, company_name, contact_type, country, how_you_promote, contact_email, social_media_link, website_link, why_elsa, publisher_already, comments)
        json_resp = {
                "success": True,
                "msg": "OK"
            }
        return HttpResponse(status=200, content=json.dumps(json_resp))

    def send_email_to_b2bsupport(self, name, contact, company_name, contact_type, country, how_you_promote, contact_email, social_media_link, website_link, why_elsa, publisher_already, comments):
        plaintext = get_template(f'{self.email_template_folder}/inquiry-submit-new.txt')
        htmly = get_template(f'{self.email_template_folder}/inquiry-submit-new.html')
        email_fill_dict = {
            "name": name,
            "company_name": company_name,
            "country": country,
            "contact": contact,
            "contact_type": contact_type,
            "how_you_promote": how_you_promote,
            "social_media_link": social_media_link,
            "website_link": website_link,
            "why_elsa": why_elsa,
            "publisher_already": publisher_already,
            "comments": comments,
            "email": contact_email,
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        subject = self.email_subject
        email.send_mail_v3_async(
            to_addrs=[contact_email], subject=subject, text_body=text_content,
            html_body=html_content
        )


class PartnerRegistry(View):
    email_template_folder = 'emails/affiliates'
    receiver_email = "b2bsupport@elsanow.io"
    if settings.ELSA_STAGE in ('development', 'staging'):
        receiver_email = "samah@elsanow.io"
    email_subject = "Greetings from ELSA! We’ve got your application"
    duplicate_email_subject = "[duplicate contact] New MQL from B2B landing page"

    base_hubspot_company_url = "https://app.hubspot.com/contacts/7353637/company/{}/"
    base_hubspot_contact_url = "https://app.hubspot.com/contacts/7353637/contact/{}/"

    def get_referrer(self, request):
        url = request.META.get('HTTP_REFERER', '')
        return url

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    def create_partnership(self, data, resp):
        partner = Partnership(
            first_name=data.get("firstname"),
            last_name=data.get("lastname"),
            email=data.get("email"),
            phone=data.get("phone_number") or data.get("phone"),
            company_name=data.get("company_name"),
            job_title=data.get("job_title") or '...',
            city=data.get("city") or '...',
            country=data.get('country', ''),
            detail_inquiry=data.get("detail_inquiry") or '...',
            hubspot_resp=json.dumps(resp)
        )
        partner.save()

    def post(self, request):
        request_data = request.body
        json_data = None
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')

        logger.info(f"Hubspot DEBUG: {json_data}")  # This line is used for debugging in the PROD invironment
        contact_email = json_data.get("email")
        name = json_data.get("name", None)
        firstname = json_data.get("firstname")
        lastname = json_data.get("lastname")
        if not name:
            name = firstname + " " + lastname

        company_name = json_data.get("company_name")
        phone_number = json_data.get("phone_number") or json_data.get("phone")

        if not contact_email or not name or not company_name or not phone_number:
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", \"company_name\", or \"phone_number\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        country = json_data.get('country', '')
        city = json_data.get('city', '') or '...'
        job_title = json_data.get("job_title") or '...'
        detail_inquiry = json_data.get("detail_inquiry") or '...'
        portal_type = json_data.get('type', 'Partnerships')

        # request demo form
        type_of_contact = json_data.get("type_of_contact", "")
        job_function = json_data.get("job_function", "")
        number_of_accounts = json_data.get("number_of_accounts", 0)
        type_account = json_data.get("type_account", "")

        promotion_package = json_data.get("promotion_package", "")
        _lead_source = json_data.get("lead_source", "Landing pages")  # set default to Landing pages if null
        lead_source = lead_source_mapper(_lead_source)
        sub_lead_source = json_data.get("sub_lead_source", "")
        website_url = json_data.get("website_url")
        fanpage_url = json_data.get("fanpage_url")
        distributor_experience = json_data.get("distributor_experience")

        if number_of_accounts:
            message = str(number_of_accounts) + ". " + type_account + ". " + detail_inquiry
        else:
            message = detail_inquiry

        # ads params
        search = json_data.get('search', self.get_referrer(request))
        query_dict = self.search_to_json(search)
        ads_params = ["utm_source",
                      "utm_medium",
                      "utm_campaign",
                      "utm_content",
                      "utm_term"]
        ads_kwargs = {key: query_dict.get(key, "") for key in ads_params}
        hubspot_tool = HubSpotTool()

        contact_kwargs = {
            "type_of_contact": type_of_contact,
            "job_function": job_function,
            "website": website_url,
            "fanpage_url": fanpage_url,
            "distributor_experience": distributor_experience,
        }

        cross_object = {
            "city": city,
            "country": country,
            "promotion_package": promotion_package,
            "lead_source": lead_source,
            "sub_lead_source": sub_lead_source
        }
        # search email/phone_number before create new hubspot contact object
        contact_id = hubspot_tool.get_contact_id(email=contact_email, phone_number=phone_number)
        if not contact_id:
            # In case the contact does not exist
            logger.info(f"Hubspot lead with informations: email: {contact_email}, phone: {phone_number},"
                        f"{ads_kwargs}, {cross_object}")
            try:
                company_obj = hubspot_tool.create_new_company_and_contact(
                    company_name=company_name,
                    client_email=contact_email,
                    client_full_name=name,
                    client_phone_number=phone_number,
                    job_title=job_title,
                    message=message,
                    ads_kwargs=ads_kwargs,
                    company_kwargs={},
                    contact_kwargs=contact_kwargs,
                    cross_object=cross_object,
                )
            except DuplicateDataError as e:
                json_resp = {
                    "success": False,
                    "error_code": "DUPLICATE_COMPANY",
                    "msg": str(e)
                }
                self.create_partnership(json_data, json_resp)
                return HttpResponse(status=400, content=json.dumps(json_resp))
            except (b2bcrm.contacts.exceptions.ApiException, b2bcrm.companies.exceptions.ApiException) as ee:
                logger.exception('hubspot error')
                try:
                    _ = json.loads(ee.body)
                except:
                    raise ee
                if _.get('category'):
                    json_resp = {
                        "success": False,
                        "error_code": _.get('category'),
                        "msg": _.get('message')
                    }
                    self.create_partnership(json_data, json_resp)
                    return HttpResponse(status=400, content=json.dumps(json_resp))
                else:
                    raise ee
        else:
            # In case the contact already exist
            json_resp = {
                "success": False,
                "msg": "Contact already exists"
            }
            self.create_partnership(json_data, json_resp)
            return HttpResponse(status=400, content=json.dumps(json_resp))

        json_resp = {
            "success": True
        }
        self.create_partnership(json_data, {**json_resp, "company_id": ""})
        self.send_email_to_b2bsupport(name, job_title, company_name, city, country, detail_inquiry, contact_email)
        return HttpResponse(status=200, content=json.dumps(json_resp))

    def send_email_to_b2bsupport(self, name, job_title, company_name, city, country, detail_inquiry, contact_email):
        plaintext = get_template(f'{self.email_template_folder}/inquiry-submit.txt')
        htmly = get_template(f'{self.email_template_folder}/inquiry-submit.html')
        email_fill_dict = {
            "name": name,
            "job_title": job_title,
            "organization": company_name,
            "city": city,
            "country": country,
            "detailed_inquiry": detail_inquiry
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        subject = self.email_subject
        email.send_mail_v3_async(
            to_addrs=[contact_email], subject=subject, text_body=text_content,
            html_body=html_content
        )


class DownloadFilePrice(View):
    def get(self, request):
        try:
            s3.update_price_data()
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'download': 'successfully',
        }), content_type='application/json', status=200)


class TurnCaptchaOnOff(View):
    def get(self, request):
        try:
            status = request.GET.get('status')
            s3.set_captcha(status)
        except Exception as e:
            return HttpResponse(json.dumps({
                'status': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'status': 'successfully',
        }), content_type='application/json', status=200)


class ClearCache(View):
    def get(self, request):
        exception = None
        try:
            path = request.GET.get('path')
            # 1 path have many cache keys
            keys = HtmlCacheKeys.get_keys(path)
            for key in keys:
                try:
                    s3.del_cache_key(key)
                except Exception as ee:
                    logger.exception('del cache keys')
                    exception = ee
            if exception:
                return HttpResponse(json.dumps({
                    'status': f"{str(exception)}",
                }), content_type='application/json', status=500)
        except Exception as e:
            logger.exception('del cache keys')
            return HttpResponse(json.dumps({
                'status': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'status': 'successfully',
        }), content_type='application/json', status=200)


class GetPrice(View):
    def get(self, request):
        try:
            from elsawebsite.utils.s3 import price
            return HttpResponse(json.dumps({
                'data': price(),
            }), content_type='application/json', status=200)
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)


class GetRatio(View):
    _get_template = 'internal/show_raw_data.html'

    def get(self, request):
        try:
            from elsawebsite.utils.s3 import currency_ratio
            _currency_ratio = currency_ratio().get('quotes', {})
            return render(request, self._get_template, context={
                'title': 'Currency Ratios',
                'data': json.dumps(_currency_ratio, indent=4, separators=('\n', ': '))
            })
            # return HttpResponse(json.dumps(_currency_ratio), content_type='application/json', status=200)
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)

    @staticmethod
    def _export_csv():
        from elsawebsite.utils.s3 import currency_ratio
        _currency_ratio = currency_ratio().get('quotes', {})
        output = []
        _time = datetime.now().strftime('%Y-%m-%d %Hh')
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename=currency-ratio-{_time}.csv'
        writer = csv.writer(response)
        writer.writerow(['SYMBOL', 'VALUE'])
        for cc in _currency_ratio:
            output.append([cc, _currency_ratio[cc]])
        writer.writerows(output)
        return response

    def post(self, request):
        try:
            return self._export_csv()
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)


class GetPriceByCode(View):
    def get(self, request):
        obj = {}
        try:
            from elsawebsite.utils.s3 import price
            data = price()
            codes = request.GET.get('code')
            memberships = request.GET.get('memberships')
            for code in codes.split(','):
                if code in data['ALL_DISCOUNT_PLAN']:
                    price_of_code = data['ALL_DISCOUNT_PLAN'][code]
                    if memberships:
                        list_membership = memberships.split(',')
                        filtered_prices = {
                            "lang": price_of_code["lang"],
                            "currency": price_of_code["currency"],
                            "base_prices": {key: price_of_code["base_prices"][key] for key in list_membership},
                            "discount_percent": {key: price_of_code["discount_percent"][key] for key in list_membership},
                            "discount_prices": {key: price_of_code["discount_prices"][key] for key in list_membership},
                            "base_usd": {key: price_of_code["base_usd"][key] for key in list_membership},
                            "usd": {key: price_of_code["usd"][key] for key in list_membership}
                        }
                        obj[code] = filtered_prices
                    else:
                        obj[code] = price_of_code
            return HttpResponse(json.dumps({
                'data': obj,
            }), content_type='application/json', status=200)
        except Exception as e:
            return HttpResponse(json.dumps({
                'data': obj,
            }), content_type='application/json', status=200)

class GetPriceBySecondCode(BasePaymentMultiVN):
    def post(self, request):
        request_data = request.body
        json_data = None
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')
        obj = {}
        try:
            discount_code = json_data.get('discount_code')
            code = json_data.get('code')
            currency = json_data.get('currency')
            memberships = json_data.get('memberships')
            lead_source = json_data.get('lead_source')
            if not discount_code or not code or not currency:
                return JsonResponse(obj)
            discount_second = DiscountSecond(code)
            is_valid = discount_second.code.is_valid(discount_code, currency, lead_source)
            if is_valid:
                amount_order = self.get_amount_second_discount_multi_obj(memberships=memberships, discount_second=discount_second, discount_code=discount_code, currency=currency)
                return JsonResponse(amount_order, content_type='application/json', status=200)
            else:
                return JsonResponse(obj)
        except Exception as e:
            logger.error(str(e))
            return JsonResponse(obj)


class GetComboByIds(View):
    def get(self, request):
        try:
            combo_ids = request.GET.get('ids')
            pattern = r'^[0-9,]+$'
            if not re.match(pattern, combo_ids) :
                return JsonResponse({"message": "Invalid combo ids"}, status=404)
            ids = [int(num) for num in combo_ids.split(",")]
            data = []
            combo_obj = Combo.get_combo_by_ids(ids)
            if combo_obj:
                for combo in combo_obj:
                    data.append({
                        "id": combo.id,
                        "combo_name": combo.combo_name,
                        "details": combo.data,
                        **combo.get_dict_info()
                    })
            return JsonResponse({"status_code": 200, "data": data})
        except Exception as e:
            raise e

class PhoneVerification(BasePaymentMultiVN):
    @staticmethod
    def send_code(phone, campaign, membership):
        sms_number = FreeVoucherPhoneLimit.get_sms_number(phone, campaign, membership)  # one number be sent sms only one time
        if not sms_number:
            sms_number = random.randint(10000, 100000)
            try:
                format_phone = utils.SMS.format_vn_phone(phone)
                if format_phone:
                    utils.SMS.send_sms(format_phone, f"ELSA verification number {sms_number}")
            except:
                logger.exception('send sms error')
            FreeVoucherPhoneLimit.new(phone=phone, campaign=campaign, membership=membership, sms_number=sms_number)
        # expire_day = (datetime.datetime.now() + datetime.timedelta(days=3)).strftime('%Y%m%d')
        signature = payment_portal.PayPalTweak.sign(f"{campaign}_{sms_number}_{phone}_{membership}")
        return signature

    def gen_vouchers(self, phone, campaign, membership, discount_second=None):
        # 19 May 2021 (louis) campaign = unique-discount-code -> too long for a prefix
        # TODO: update for got it!!! (mark used external voucher)
        campaign = campaign.split('-')[0]
        row = FreeVoucherPhoneLimit.get(phone=phone, campaign=campaign, membership=membership)
        vouchers = []
        if row:
            if row.voucher:
                vouchers = row.voucher.split(',')
            # In one campaign: Limitation: 1 phone number can not get > 1 voucher
            if not vouchers:
                vouchers = self.free_voucher(membership_param=membership,
                                             prefix=campaign,
                                             is_new=False)

                row.voucher = ','.join(vouchers)
                row.save()

                if discount_second:
                    DiscountCode.count_apply(discount_second)
        return vouchers

    def get(self, request):
        phone = request.GET.get('phone')
        campaign = request.GET.get('campaign')
        sms_number = request.GET.get('sms_number')
        signature = request.GET.get('signature')
        discount_second = request.GET.get('discount_second')
        membership = request.GET.get('membership')
        print(request.GET.dict())
        if sms_number and signature and campaign and phone:
            check_signature = payment_portal.PayPalTweak.sign(f"{campaign}_{sms_number}_{phone}_{membership}")
            if signature == check_signature:
                return HttpResponse(json.dumps({'vouchers': self.gen_vouchers(phone, campaign, membership,
                                                                              discount_second=discount_second)}),
                                    content_type='application/json', status=200)
            else:
                return HttpResponse(json.dumps({'error': 'Invalid data'}),
                                    content_type='application/json', status=400)
        return HttpResponse(json.dumps({'error': 'Invalid data'}),
                            content_type='application/json', status=400)


class PhoneVerificationExternalVoucher(PhoneVerification):
    @staticmethod
    def send_sms_code(**kwargs):
        phone = kwargs['phone']
        discount_code = kwargs['discount_code']
        membership = kwargs['membership']
        # one number be sent sms only one time
        sms_number = FreeVoucherPhoneLimit.get_sms_number(phone, discount_code, membership)
        if not sms_number:
            sms_number = random.randint(10000, 100000)
            try:
                format_phone = utils.SMS.format_vn_phone(phone)
                if format_phone:
                    utils.SMS.send_sms(format_phone, f"ELSA verification number {sms_number}")
            except:
                logger.exception('send sms error')
            FreeVoucherPhoneLimit.new(campaign=discount_code,
                                      sms_number=sms_number,
                                      **kwargs)
        signature = payment_portal.PayPalTweak.sign(f"{discount_code}_{sms_number}_{phone}_{membership}")
        return signature

    def gen_vouchers(self, phone, discount_code, membership, discount_second=None):
        row = FreeVoucherPhoneLimit.get(phone=phone, campaign=discount_code, membership=membership)
        if row:
            vouchers = []
            if row.voucher:
                vouchers = row.voucher.split(',')
            # In one campaign: Limitation: 1 phone number can not get > 1 voucher
            if not vouchers:
                data = row.data
                payment_info = {
                    'data_order': {
                        'check_external_vouchers': data.get('check_external_vouchers', []),
                        'combo': data.get('combo'),
                    }
                }
                crm_id = data.get('crm_id')
                order_no = f'{crm_id}_sms_{row.sms_number}'

                # ORDER OF ARGUMENTS ARE IMPORTANT
                obj = {
                    'order_no': order_no,
                    'crm_id': crm_id,
                    '_type': data.get('type'),
                    'customer_name': data.get('name'),
                    'customer_country': 'VN',
                    'customer_email': data.get('email'),
                    'phone': phone,
                    'lead_source': data.get('lead_source'),
                    'discount_code': discount_code,
                    'price_reducing_code': discount_second,
                    'membership': membership,
                    'quantity': 1,
                    'amount': 0,
                    'currency': 'vnd',
                    'device': data.get('device'),
                    'method': 'Discount 100%',
                    'payment_info': payment_info,
                }
                voucher_list = self.success_payment(**obj)
                # ['TELVIHA2DSYRXHA3A (Khóa học nói tiếng Anh ELSA 1 năm)']

                voucher = ','.join(voucher_list)
                voucher = re.sub(r"\([^()]*\)", "", voucher)

                row.voucher = voucher.strip()
                row.save()

                vouchers.append(voucher)
            return vouchers
        return None

    def get(self, request):
        phone = request.GET.get('phone')
        discount_code = request.GET.get('campaign')
        sms_number = request.GET.get('sms_number')
        signature = request.GET.get('signature')
        discount_second = request.GET.get('discount_second')
        membership = request.GET.get('membership')
        print(request.GET.dict())
        if sms_number and signature and discount_code and phone:
            check_signature = payment_portal.PayPalTweak.sign(f"{discount_code}_{sms_number}_{phone}_{membership}")
            print(check_signature)
            if signature == check_signature:
                vouchers = self.gen_vouchers(phone, discount_code, membership, discount_second=discount_second)
                return HttpResponse(json.dumps({'vouchers': vouchers}), content_type='application/json', status=200)
            else:
                return HttpResponse(json.dumps({'error': 'Invalid data'}), content_type='application/json', status=400)
        return HttpResponse(json.dumps({'error': 'Invalid data'}), content_type='application/json', status=400)


class ContactSubmit(BaseLandingPageView):
    captcha = True
    captcha_site_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY
    captcha_secret_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY

    email_template_folder = 'emails'
    receiver_email = "support@elsanow.io"
    if settings.ELSA_STAGE in ('development', 'staging'):
        receiver_email = "samah@elsanow.io"
    email_subject = "Contact Inquiry Submission"

    def post(self, request):
        request_data = request.body
        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')
        contact_email = json_data.get("email")
        name = json_data.get("name")
        phone_number = json_data.get("phone_number") or json_data.get("phone")
        message = json_data.get("message") or '...'
        school_employee = json_data.get("school_employee", 0)

        if not contact_email or not name or not phone_number:
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", or \"phone_number\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))
        json_resp = {
            "success": True,
            "msg": "Contact form Submitted."
        }
        self.send_email_to_b2bsupport(name, school_employee, phone_number, message, contact_email)
        return HttpResponse(status=200, content=json.dumps(json_resp))

    def send_email_to_b2bsupport(self, name, school_employee, phone_number, message, contact_email):
        plaintext = get_template(f'{self.email_template_folder}/contact-submit.txt')
        htmly = get_template(f'{self.email_template_folder}/contact-submit.html')
        email_fill_dict = {
            "name": name,
            "phone_number": phone_number,
            "contact_email": contact_email,
            "message": message,
            "school_employee": school_employee
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        subject = self.email_subject
        email.send_mail_v4_async(
            to_addrs=[self.receiver_email], subject=subject, text_body=text_content,
            html_body=html_content, cc_to_b2bsupport=False, from_addr=contact_email
        )


class RequestAPIKey(LandingPageB2BView):
    def send_email_to_support(self, company_name, contact_name, contact_email, country, contact_phone_number, note, plan,
                              contact_id='', company_id='', _type='New'):
        plaintext = get_template('emails/request-api-notify-en.txt')
        htmly = get_template('emails/request-api-notify-en.html')
        email_fill_dict = {
            "company_name": company_name,
            "contact_name": contact_name,
            "contact_email": contact_email,
            "country": country,
            "contact_phone_number": contact_phone_number,
            "plan": plan,
            "note": note,
            "contact_hubspot_url": self.base_hubspot_contact_url.format(contact_id),
            "company_hubspot_url": self.base_hubspot_company_url.format(company_id),
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        subject = 'New request API Key'
        if _type != 'New':
            subject = '[duplicate contact] ' + subject
        email.send_mail_v3_async(
            to_addrs=[self.receiver_email], subject=subject, text_body=text_content,
            html_body=html_content
        )

    def post(self, request):
        request_data = request.body
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            json_data = request.POST
        if not json_data:
            return HttpResponse(status=400, content='No data!')
        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        logger.info(f"Hubspot DEBUG: {json_data}")

        contact_email = json_data.get("email")
        first_name = json_data.get('first_name')
        last_name = json_data.get('last_name')
        name = first_name + " " + last_name
        company_name = json_data.get("company_name")
        phone_number = json_data.get("phone_number")

        if not contact_email or not name or not company_name or not phone_number:
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        country = json_data.get("country", "")
        plan = json_data.get("plan", "")
        detail_inquiry = json_data.get("inquiry", "")

        # search email/phone_number before create new hubspot contact object
        hubspot_tool = HubSpotTool()
        contact_id = hubspot_tool.get_contact_id(email=contact_email, phone_number=phone_number)
        if not contact_id:
            # In case the contact does not exist
            logger.info(f"Hubspot lead with information: email: {contact_email}, phone: {phone_number}")
            contact_kwargs = {
                "user_plan": plan,
                "detail_inquiry": detail_inquiry,
                "hubspot_owner_id": "146382441"  # Gretchen Nguyen
            }
            cross_object = {
                "country": country,
                "lead_source": "Website / Landing page",
                "hs_lead_status": "NEW",
            }
            company_obj, json_resp = self.hubspot_new_company_and_contact(hubspot_tool=hubspot_tool,
                                                                          company_name=company_name,
                                                                          client_email=contact_email,
                                                                          client_full_name=name,
                                                                          client_phone_number=phone_number,
                                                                          job_title='',
                                                                          message='',
                                                                          contact_kwargs=contact_kwargs,
                                                                          cross_object=cross_object)

            if json_resp is not None:
                return HttpResponse(status=400, content=json.dumps(json_resp))

            # if company_obj is not None:
            #     company_id = "" #company_obj.id
            #     self.send_email_to_support(company_name=company_name,
            #                                contact_name=name,
            #                                contact_email=contact_email,
            #                                contact_phone_number=phone_number,
            #                                note=detail_inquiry,
            #                                plan=plan,
            #                                country=country,
            #                                contact_id=contact_id,
            #                                company_id=company_id)
            # self.send_email_to_client(contact_name=name, contact_email=contact_email, subject="Greetings from ELSA! We’ve got your inquiry")
        else:
            # In case the contact already exist
            # self.send_email_to_support(company_name=company_name,
            #                            contact_name=name,
            #                            contact_email=contact_email,
            #                            contact_phone_number=phone_number,
            #                            note=detail_inquiry,
            #                            plan=plan,
            #                            country=country,
            #                            contact_id=contact_id,
            #                            _type="Duplicated")
            json_resp = {
                "success": False,
                "error_code": "CONTACT_EXISTS"
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))
        json_resp = {
            "success": True
        }
        return HttpResponse(status=200, content=json.dumps(json_resp))


class ApplicationForm(BaseLandingPageView):
    captcha = True
    captcha_site_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY
    captcha_secret_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY

    @staticmethod
    def send_email(payload, receiver_email, attachment):
        plaintext = get_template('emails/application-form.txt')
        htmly = get_template(f'emails/application-form.html')
        email_fill_dict = {
            'first_name': payload.get('first_name', ''),
            'last_name': payload.get('last_name', ''),
            'email': payload.get('email', ''),
            'phone_number': payload.get('phone_number', ''),
            'profile_url': payload.get('profile_url', ''),
            'city': payload.get('city', ''),
            'country': payload.get('country', ''),
            'note': payload.get('note', ''),
            'position_url': payload.get('url', ''),
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        email.send_mail_v4_async(
            to_addrs=[receiver_email], subject='New Application', cc_to_b2bsupport=False,
            text_body=text_content, html_body=html_content, attachment=attachment
        )

    @staticmethod
    def send_email_to_applicant(payload, cc_to_hr):
        plaintext = get_template('emails/application-form-thank-you.txt')
        htmly = get_template(f'emails/application-form-thank-you.html')
        receiver_email = payload.get('email', ''),
        email_fill_dict = {
            'first_name': payload.get('first_name', ''),
            'last_name': payload.get('last_name', ''),
            'role_name': payload.get('role_name', ''),
        }
        text_content = plaintext.render(email_fill_dict)
        html_content = htmly.render(email_fill_dict)
        email.send_mail_v4_async(
            to_addrs=[receiver_email], subject='Thank You', cc_to_b2bsupport=False, cc_to_hr=cc_to_hr,
            text_body=text_content, html_body=html_content
        )

    def post(self, request):
        error = {}
        attachment = None
        if not self.check_captcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))
        if 'first_name' not in request.POST:
            error['first_name'] = 'required'
        if 'last_name' not in request.POST:
            error['last_name'] = 'required'
        if 'email' not in request.POST:
            error['email'] = 'required'
        if 'phone_number' not in request.POST:
            error['phone_number'] = 'required'
        if 'country' not in request.POST:
            error['country'] = 'required'
        if 'resume_file' not in request.FILES:
            error['resume_file'] = 'required'
        else:
            uploaded_file = request.FILES['resume_file']
            buffer = uploaded_file.read()
            # todo: validate real mime type
            mime = magic.from_buffer(buffer, mime=True)
            if mime not in [
                'application/pdf',
                'application/msword',
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'text/plain'
            ]:
                error['resume_file'] = 'content_type'
            else:
                attachment = {
                    "file_content": base64.b64encode(buffer).decode(),
                    "file_name": uploaded_file.name,
                    "file_type": mime,
                }
        if len(error) > 0:
            return JsonResponse({'success': False, 'error': error})

        payload = json.loads(json.dumps(request.POST))
        receiver_email = cc_to_hr = 'people@elsanow.io'
        if payload['country_iso2'].lower() == 'vn':
            receiver_email = cc_to_hr = 'hrvn@elsanow.io'
        if settings.ELSA_STAGE in ('development', 'staging'):
            receiver_email = cc_to_hr = 'samah@elsanow.io'
        self.send_email(payload, receiver_email, attachment)
        self.send_email_to_applicant(payload, cc_to_hr)
        return JsonResponse({'success': True})


class ElsaGlobalConfig(View):
    def get(self, request):
        return JsonResponse({'elsa_info': get_elsa_info()})


class GetIP(View):
    def get(self, request):
        return JsonResponse({'ip': real_ip(request), 'country': get_country(request)})


class ClearMemCache(View):
    def get(self, request):
        token_hook = request.GET.get('token_hook', '')
        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)

        cache_key = request.GET.get('key')
        if not cache_key:
            return JsonResponse({'status': 'Fail', 'message': 'No key found'})

        s3.del_cache_key(cache_key)
        return JsonResponse({'status': 'OK', 'message': f'{cache_key} is removed'})
