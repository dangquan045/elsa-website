import datetime
import json
import logging
import time
from urllib import parse
import uuid
import re
import requests

from django.template import Template, RequestContext
from django.utils import timezone
from django.utils.http import is_safe_url
from django.views import View
from django.shortcuts import render
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.conf import settings

from api.models import ChatbotLead, OrderVAT, TrackingLeadSource
from combo.models import Combo
from configuration.data import configuration
from elsawebsite.discount_plan import DiscountSecond
from zohoelsa.models import Leads, LeadsGlobal
from . import utils
from .payment.vietnam_payment import BasePaymentMultiVN
from .utils import zoho, gsheet
from helper import profile as pf
from elsawebsite.utils.zoho_helpers import email_validator, check_phone
from elsawebsite.utils.redis import mem_cache as EXCHANGE_CRM_MEM
from elsawebsite.utils.currency_format import currency_mapping
from elsawebsite.utils.email import hidden_email
from elsawebsite.utils import s3, get_ip
from elsawebsite.settings import CRM_DEAL_CACHE_KEY_PREFIX, CRM_LEAD_CACHE_KEY_PREFIX
from .utils.province import get_vn_provinces
from .utils.throttling import real_ip
from .utils.website import get_time
from observability.otel import start_span, capture_exception

DEFAULT_PREFIX = 'VNTEL'
logger = logging.getLogger(__name__)


class BaseLeadView(BasePaymentMultiVN):
    post_template = 'vn/pay_now_payment.html'
    add_payoo_param = True
    lead_source_default = ''
    prefix_default = 'VNTEL'
    allow_discount = True
    allow_paypal = False
    not_allow_cod = False
    allow_payoo_qr = True
    allow_sms_viettel = False
    is_upgrade = False
    tracking_lead = True
    unused_money = 0
    check_discount_url = '/payment/check-discount-multi'

    @pf.run_async_in_thread
    def save_web_tracking_lead_source_first_time(self, crm_id, wtls, **kwargs):
        if 'email' in kwargs:
            del kwargs['email']
        TrackingLeadSource.get_or_create(crm_id=crm_id, web_tracking_lead_source=wtls, **kwargs)

    @pf.run_async_in_thread
    def save_web_tracking_lead_source(self, crm_id, wtls, **kwargs):
        if 'email' in kwargs:
            del kwargs['email']
        TrackingLeadSource.saving(crm_id=crm_id, web_tracking_lead_source=wtls, **kwargs)

    def get_referrer(self, request):
        url = request.META.get('HTTP_REFERER', '')
        return url

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    def get_query_dict(self, request):
        search = request.POST.get('search', self.get_referrer(request))
        return self.search_to_json(search)

    def render(self, request, name, email, phone, membership, lead_source, discount_code, currency, crm_id, site_code, crm_type='LEAD', combo_obj=None, global_configuration=None):
        list_packages = []
        if re.search( r'(?<!\d)0 x', membership ):
            membership = membership.replace("0 x ", "")
        if combo_obj is not None:
            # discount_first = combo_obj.get_dict_info()
            order_description, amount_order = combo_obj.get_total_info()
            discount_first = {
                'currency': combo_obj.combo_currency,
                'membership': combo_obj.get_multiple_membership(),
                'order_description': order_description,
                'discount_price': amount_order,
                'combo_id': combo_obj.id,
            }
        else:
            try:
                if site_code:
                    discount_first = self.get_prices_catalog(site_code, membership)
                else:
                    discount_first = self.get_first_discount_membership_info_dict(membership,
                                                                            discount_code=discount_code,
                                                                            currency=currency)
            except:
                discount_first = self.get_first_discount_membership_info_dict(membership,
                                                                          discount_code=discount_code,
                                                                          currency=currency)
            order_description = discount_first['order_description']
            list_packages = discount_first['list_packages']
            amount_order = discount_first['discount_price']
            if discount_code in settings.YOLA_DISCOUNT_CODES and 'one_year_credit' in membership:
                # order_description += ' and Mã kích hoạt YOLA 1 năm'
                order_description = f'Combo {order_description} & YOLA Lexis 1 năm'
                list_packages = [{
                    "package_name": f'Combo {order_description} & YOLA Lexis 1 năm',
                    "package_name_short": f'Combo {order_description} & YOLA Lexis 1 năm',
                    "discount_price": amount_order,
                }]
        if 'six_months_credit' in membership and ' and ' not in membership:
            self.allow_sms_viettel = True

        if self.check_is_upgrade(request):
            self.is_upgrade = True
            if self.unused_money > 0:
                self.allow_discount = False
            self.not_allow_cod = True
            if self.unused_money > amount_order:
                fail_template = self.get_fail_template('VN')
                return render(request, fail_template, {'error_message': 'Rất tiếc, hiện tại không có gói nâng cấp nào dành cho bạn. Vui lòng quay lại sau hoặc liên hệ tổng đài CSKH để được hỗ trợ.'})

        try:
            if lead_source == 'LP_CS' and discount_code == 'IDTEL':
                format_phone = phone
            else:
                format_phone = utils.SMS.format_vn_phone(phone)
                if not format_phone:
                    return HttpResponse(f"Số điện thoại {phone} của bạn chưa đúng định dạng. "
                                        f"Vui lòng đăng ký lại thông tin hoặc liên hệ "
                                        f"EMAIL: <a href='mailto:support@elsanow.io'>support@elsanow.io</a>"
                                        f" hoặc gọi SDT: <a href='tel:0904065063'>0904 065 063</a>")
        except:
            logger.exception(f'format_vn_phone {phone}')
            return HttpResponse(f"Số điện thoại {phone} của bạn chưa đúng định dạng. "
                                f"Vui lòng đăng ký lại thông tin hoặc liên hệ "
                                f"EMAIL: <a href='mailto:support@elsanow.io'>support@elsanow.io</a>"
                                f" hoặc gọi SDT: <a href='tel:0904065063'>0904 065 063</a>")
        if discount_code == 'FAMILYVN':
            logger.info(f'FAMILY PLAN: [render] crm_id={crm_id} site_code_param={site_code!r} site_code_post={request.POST.get("site_code", "")!r}')
        return render(request, self.post_template,
                      {
                          'environ': settings.ENVIRON,
                          'check_discount_url': self.check_discount_url,
                          'membership': membership,
                          'order_description': order_description.replace(' and ', '</br>'),
                          'list_packages': list_packages,
                          'name': name,
                          'email': email,
                          'type': crm_type,
                          'phone': phone,
                          'format_phone': format_phone,
                          'record_id': crm_id,
                          'lead_source': lead_source,
                          'web_tracking_lead_source': request.POST.get('web_tracking_lead_source', ''),
                          'discount_code': discount_code,
                          'is_mobile': self.is_mobile(request),
                          'price': int(amount_order),
                          **self.extra_params(request),
                          'allow_discount': self.allow_discount,
                          'allow_paypal': self.allow_paypal,
                          'allow_sms_viettel': self.allow_sms_viettel,
                          'not_allow_cod': self.not_allow_cod,
                          'allow_payoo_qr': self.allow_payoo_qr,
                          'is_upgrade': self.is_upgrade,
                          'unused_money': self.unused_money,
                          'site_code': request.POST.get('site_code', site_code),
                          'user_id': request.POST.get('user_id', ''),
                          'session_token': request.POST.get('session_token', ''),
                          'display_discount': {
                                'OL': {
                                    'can_apply': True,
                                    'code': '',
                                    'value': '',
                                }
                            },
                          'tracking_lead': self.tracking_lead,
                          'discount_first': discount_first,
                          'vn_provinces': get_vn_provinces(),
                          'configuration_global': global_configuration or configuration(),
                          'time': get_time(),
                          'currency': currency,
                          'combo': combo_obj.data if combo_obj is not None else False,
                          'client_config': json.loads(request.POST.get('config', '{}')),
                          "lead_source_config": {
                              "titok_pixel": "C9UUI5BC77UDNJM2SIKG"
                          }
                      })

    @staticmethod
    def check_phone_submit(phone, email):
        """
        Check if this phone has submit today
        2022/08/08: https://elsacorp.atlassian.net/browse/WB-1563: new leadsource - new lead
        """
        check = Leads.objects.filter(phone=phone, email=email).last()
        if check:
            now = timezone.now()
            try:
                time_check = now - check.created
            except:
                time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return check
        return False

    @staticmethod
    def validate_form(phone, name):
        # ------------ Validate Form ----------
        message = []
        validate_status = True
        if len(name) == 0:
            validate_status = False
            message.append('empty_name')
        elif len(name) > 80:
            validate_status = False
            message.append('max_name')
        if not re.match(r"^[+]*[(]{0,1}[0-9]{1,4}[)]{0,1}[-\s\./0-9]*$", phone):
            validate_status = False
            message.append('wrong_phone_format')

        return {'validate_status': validate_status, 'message': message}

    @staticmethod
    def validate_form_name(name):
        message = []
        validate_status = True
        if len(name) == 0:
            validate_status = False
            message.append('Name is empty')
        elif len(name) > 40:
            validate_status = False
            message.append('Your name is too long!')
        elif len(name.split('.')) > 1:
            validate_status = False
            message.append('Your name is invalid!')

        return {'validate_status': validate_status, 'message': message}

    def handle_registration_form(self, request):
        """
        Improve function handle_registration_form:
        - Create Fake LEAD ID
        - Run create CRM LEAD in another thread to reduce response time and avoid CRM ERROR affect
        - Required: FE need to call API to exchange Fake LEAD ID with Real CRM ID (via redis cache)
        - Required: Clear cache action
        - 27/05/2022: allow multiple packages & membership dict
        """
        # global EXCHANGE_CRM_MEM
        combo = int(request.POST.get('combo', 0))
        currency = request.POST.get('currency', 'vnd')
        membership = request.POST.get('membership', '')
        membership_dict_raw = request.POST.get('membership_dict')
        membership_dict = None
        if not membership and membership_dict_raw:
            try:
                membership_dict = json.loads(membership_dict_raw)
                membership = BasePaymentMultiVN.join_memberships(membership_dict)
            except Exception as e:
                logger.warning(f'incorrect membership_dict_raw format {membership_dict_raw} from {request.path}')
                capture_exception(e)
        membership = membership or 'one_year_credit_premium'
        combo_obj = None
        if combo:
            combo_obj = Combo.get_combo_by_id(combo)
        if combo_obj:
            membership = combo_obj.get_multiple_membership()
            currency = combo_obj.combo_currency
            if currency != 'vnd':
                logger.warning(f'combo currency is not vnd: {combo_obj.id} {currency}')
                template = Template(f"Sorry, the currency '{currency}' is not supported")
                return HttpResponse(template.render(RequestContext(request)))

        if combo_obj is None and not self.validate_membership(membership, membership_dict=membership_dict):
            logging.warning(f'membership {membership} is not correct')
            template = Template(f"Sorry, the membership code '{membership}' is not correct")
            return HttpResponse(template.render(RequestContext(request)))

        _email = request.POST.get('email', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        country = request.POST.get('country', '')
        site_code = request.POST.get('site_code', '')
        lead_source = request.POST.get('lead_source', self.lead_source_default)
        discount_code = request.POST.get('discount_code', self.prefix_default)
        _email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", _email) else _email

        if not country:
            validating_result = self.validate_form_name(name)
            valid_phone = utils.SMS.format_vn_phone(phone)
            if not validating_result.get('validate_status'):
                url = request.META.get('HTTP_REFERER')
                return HttpResponse(','.join(validating_result.get('message')))

            if not valid_phone:
                return HttpResponse("Số điện thoại của bạn chưa đúng định dạng. Vui lòng đăng ký lại thông tin hoặc liên hệ EMAIL: <a href='mailto:support@elsanow.io'>support@elsanow.io</a> hoặc gọi SDT: <a href='tel:0904065063'>0904 065 063</a>")

        request_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        while request_id in EXCHANGE_CRM_MEM:
            request_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        # logger.info(f'Submit form: request_id {request_id} request {request.POST.dict()}')
        self.web_tracking_handler(request, request_id)
        global_configuration = configuration()
        tmp = self.crm_handler(request, name, _email, phone, membership, lead_source, discount_code, currency,
                               request_id=request_id,
                               combo_obj=combo_obj,
                               global_configuration=global_configuration)
        if type(tmp) == dict and not tmp['validate_status']:
            url = self.invalid_data_redirect_url(request, membership, lead_source, discount_code, tmp)
            return HttpResponseRedirect(url)

        if discount_code == 'FAMILYVN':
            logger.info(f'FAMILY PLAN: [new-payment] crm_id={request_id} site_code={site_code!r} email={_email}')
        return self.render(request, name, _email, phone, membership, lead_source, discount_code, currency, request_id, site_code,
                           crm_type='LEAD', combo_obj=combo_obj,
                           global_configuration=global_configuration)

    def web_tracking_handler(self, request, request_id):
        wtls = request.POST.get('web_tracking_lead_source', '')
        # or f"{lead_source}_{discount_code}" ? -> save too much (for example VN pages we don't need to track)
        if wtls:
            # For pages we want to track (Referrals/Affiliates)
            self.save_web_tracking_lead_source_first_time(request_id, wtls,
                                                          query_dict=self.get_query_dict(request),
                                                          cookie=request.COOKIES,
                                                          user_ip=real_ip(request))

    def invalid_data_redirect_url(self, request, membership, lead_source, discount_code, validating_result):
        message = ','.join(validating_result["message"])
        url = request.META.get('HTTP_REFERER', 'https://elsaspeak.com/payment/quantity-payment')
        if not request.POST.dict():  # losing the data -> need resubmit (eg. when user refresh)
            return url
        '''
        choosing between HTTP_REFERER and quantity-payment
        if HTTP_REFERER: add alert to all landing page to show the input error -> not feasible
        if quantity-payment: make sure to include lead source and keep other query params
        '''
        _ = url.split('?')
        if len(_) > 1:
            query_string = _[-1]
        else:
            query_string = ''

        query_string = query_string.split('&error=')[0]
        param_map = {
            'lead_source': lead_source,
            'discount_code': discount_code,
            'member_quantity': '{' + f'"{membership}":"1"' + '}',
            'is_extra_member': '1' if membership not in ['lifetime_membership', 'one_year_credit',
                                                         'two_years_credit'] else ''
        }
        for key in param_map:
            if query_string == '':
                query_string = f'{key}={param_map[key]}'
            elif key not in query_string:
                query_string = f'{query_string}&{key}={param_map[key]}'
        url = f'/payment/quantity-payment?{query_string}&error={message}'
        return url

    @staticmethod
    def create_lead_database(name, phone, email, lead_source, membership,
                             facebook_adset='', utm_source='', utm_campaign='', utm_content='', utm_term='',
                             gclid_field='', **kwargs):
        lead = Leads(
            email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
            utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
            utm_content=utm_content, utm_term=utm_term, data={**kwargs, 'gclid_field': gclid_field},
            CRMID=kwargs.get('CRMID', '')
        )
        try:
            logger.info(f"Sync lead to database {lead.CRMID}")
            lead.save()
        except Exception as e:
            logger.error(f"Fail sync lead to database {lead.CRMID}")
            capture_exception(e)

        return lead


    @staticmethod
    def create_lead_crm(*args, **kwargs):
        return zoho.create_lead_crm(*args, **kwargs)

    @staticmethod
    def update_lead_package(lead, membership, order_info={}, post_data=None, query_dict=None, cookie=None, lead_source=''):
        post_data = post_data or {}
        query_dict = query_dict or {}
        cookie = cookie or {}
        user_agent = cookie.get("user_agent", "")
        if len(user_agent) > 255:
            user_agent = user_agent[0:255]

        tracking_parameters = {
            "Lead_Source": post_data.get("lead_source") or order_info.get("Lead_Source") or lead_source,
            "UTM_Medium_1": query_dict.get("utm_medium") or post_data.get("utm_medium") or "",
            "UTM_Source": query_dict.get("utm_source") or post_data.get("utm_source") or "",
            "Source_List": query_dict.get("utm_source") or post_data.get("utm_source") or "",
            "UTM_Campaign": query_dict.get("utm_campaign") or post_data.get("utm_campaign") or "",
            "UTM_Content": query_dict.get("utm_content") or post_data.get("utm_content") or "",
            "UTM_Term": query_dict.get("utm_term") or post_data.get("utm_term") or "",
            "campaign_id": query_dict.get("campaign_id", "") or query_dict.get("campaignid", ""),
            "adset_id": query_dict.get("adset_id", "") or query_dict.get("adgroupid", ""),
            "ads_id": query_dict.get("ads_id", "") or query_dict.get("adid", ""),
            "placement": query_dict.get("placement", ""),
            "G_Keyword": query_dict.get("keyword", ""),
            "G_Matchtype": query_dict.get("matchtype", ""),
            "GCLID_Field": query_dict.get("gclid", ""),
            "FBCLID_Field": cookie.get("_fbc", ""),
            "fbp": cookie.get("_fbp", ""),
            "ga": cookie.get("_ga", ""),
            "gid": cookie.get("_gid", ""),
            "browser_id": cookie.get("browser_id", ""),
            "visits": cookie.get("visits", ""),
            "user_agent": user_agent,
            "user_ip": cookie.get("user_ip", ""),
            "assess_status": query_dict.get("status", ""),
            "blog_author": post_data.get("blog_author") or query_dict.get("blog_author", ""),
            "Referrer_URL": post_data.get("referrer-url", ""),
        }

        try:
            zoho.update_crm_fields(lead.CRMID, {**order_info, **tracking_parameters}, _type="LEAD")
            lead.membership = membership
            data = lead.data
            data.update({
                'order_info': order_info
            })
            lead.data = data
            lead.save()
        except:
            pass

    @pf.logger_args
    @pf.run_async_in_thread
    def save_lead(self, request, name, phone, email, lead_source, membership,
                  facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
                  post_data={}, query_dict={}, order_info={}, cookie={}, request_id=None,
                  **kwargs):
        crm_id = request_id

        if not self.not_allow_cod:
            user_ip = real_ip(request)
            try:
                lead = self.check_phone_submit(phone, email)
                if lead:
                    crm_id = lead.CRMID
                    self.save_exchange_info(request_id, crm_id, query_dict=query_dict, cookie=cookie,
                                            wtls=request.POST.get('web_tracking_lead_source', ''),
                                            user_ip=real_ip(request))
                    self.update_lead_package(
                        lead,
                        membership,
                        order_info=order_info,
                        post_data=post_data,
                        query_dict=query_dict,
                        cookie=cookie,
                        lead_source=lead_source,
                    )
                    return
            except:
                pass
            try:
                if len(name) > 40 or ".com" in name:
                    crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
                    logger.warning(f"Lead name incorrect. Using fake lead id: {crm_id}")
                else:
                    crm_id = self.create_lead_crm(name=name, phone=phone, email=email, lead_source=lead_source,
                                                membership=membership, post_data=post_data, query_dict=query_dict,
                                                order_info=order_info, cookie=cookie, **kwargs)
            except Exception as e:
                logger.exception(f'create crm lead fail - request_id {request_id}')
                capture_exception(e)
            self.save_exchange_info(request_id, crm_id, query_dict=query_dict, cookie=cookie,
                                    wtls=request.POST.get('web_tracking_lead_source', ''),
                                    user_ip=real_ip(request))

            lead = self.create_lead_database(name, phone, email, lead_source, membership,
                                        facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
                                        **{'CRMID': crm_id, **kwargs, 'post_data': post_data, 'query_dict': query_dict,
                                        'cookie': cookie, 'order_info': order_info, 'user_ip': user_ip})


    def save_exchange_info(self, request_id, crm_id, query_dict={}, cookie={}, wtls=None, user_ip=''):
        # global EXCHANGE_CRM_MEM
        EXCHANGE_CRM_MEM[request_id] = crm_id
        # wtls = self.get_web_tracking_lead_source(request_id)
        # get data query_dict, cookie from database
        # _ = TrackingLeadSource.get_tracking(request_id)
        if wtls:
            self.save_web_tracking_lead_source_first_time(crm_id, wtls,
                                                          query_dict=query_dict,
                                                          cookie=cookie,
                                                          user_ip=user_ip)

    def extra_params(self, request):
        return {}

    def post(self, request):
        """
        Create CRM lead
        """
        return self.handle_registration_form(request)

    def get(self, request):
        return HttpResponseRedirect("/")

    def get_first_discount_membership_info_dict(self, membership, discount_code='', currency=''):
        return self.get_first_discount_multiple_membership_info_dict(membership, discount_code=discount_code, currency=currency)

    def crm_handler(self, request, name, email, phone, membership, lead_source, discount_code, currency,
                    request_id=None,
                    combo_obj=None,
                    support_other_currencies=False,
                    global_configuration=None):
        facebook_adset = request.POST.get('facebook_adset', '')
        gclid_field = request.POST.get('gclid_field', '')
        utm_source = request.POST.get('source')
        utm_campaign = request.POST.get('campaign', '')
        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')

        validate_info = self.validate_form(phone, name)
        if not validate_info['validate_status']:
            return self.validate_form_response(validate_info)
        if currency != 'vnd' and not support_other_currencies:
            validate_info = {'validate_status': False, 'message': [f"Sorry, the currency '{currency}' is not supported"]}
            return self.validate_form_response(validate_info)

        # -----------------------------
        # Step 1: get amount dict (key: membership - value: price)
        if combo_obj is not None:
            order_description, amount_order = combo_obj.get_total_info()
            amount_dict = combo_obj.get_amount_dict()
            currency = combo_obj.combo_currency
        else:
            order_description, amount_order, _currency = \
                self.get_first_discount_amount_and_description_and_currency(membership,
                                                                            discount_code=discount_code,
                                                                            currency=currency)
            currency = _currency
            amount_dict = self.get_amount_dict(membership, discount_code=discount_code, currency=currency)

        self.unused_money = 0
        if self.check_is_upgrade(request):
            site_code = request.POST.get('site_code')
            session_token = request.POST.get('session_token')
            self.unused_money = self.get_unused_money(session_token, currency, site_code)
            memberships = self.break_memberships(membership)
            if len(memberships) == 1:
                amount_dict = {list(memberships.keys())[0]: amount_order - self.unused_money}

        currency_check = currency_mapping(currency).lower()
        _ratio = 1
        if currency_check != 'vnd':
            global_configuration = global_configuration or configuration()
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
            elif currency_check == 'brl':
                _ratio = global_configuration.get('BRLVND') or settings.CRM_BRL_VND_RATIO
            elif currency_check == 'usd':
                _ratio = global_configuration.get('USDVND') or settings.CRM_USD_VND_RATIO
            elif currency_check == 'sgd':
                _ratio = global_configuration.get('SGDVND') or settings.CRM_SGD_VND_RATIO
            else:
                _ratio = self.get_cc_ration(currency, 'VND')
            amount_order = int(amount_order * _ratio)
            _tmp = {name: int(float(amount_dict[name]) * float(_ratio)) for name in amount_dict}
            amount_dict = _tmp
        # -----------------------------
        # Step 2: CRM params: new_param, order_info, query_dict, post_data
        new_param = {
            'campaign_id': request.POST.get('campaign_id'),
            'adset_id': request.POST.get('adset_id'),
            'ads_id': request.POST.get('ad_id'),
            'Amount': amount_order,
            'Package': membership,
            'quantity_package': membership,
            'Package_Name': order_description.upper(),
            'Discount_Code_Selling_Price': discount_code,
        }
        order_info = {
            'Lead_Source': lead_source,
            'Discount_Code': discount_code,
            'Discount_Code_Selling_Price': discount_code,
            'Amount': int(amount_order - self.unused_money * _ratio),
            'Package': membership,
            'quantity_package': membership,
            'amount_dict': amount_dict,
            'Package_Name': order_description.upper(),
            'Currency': 'VND',
            'package_payment': membership,
        }
        if combo_obj is not None:
            order_info['combo'] = combo_obj.id
            order_info['combo_name'] = combo_obj.combo_name
        email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
                                                            email) else email
        query_dict = self.get_query_dict(request)
        post_data = request.POST.dict()
        referrer_url = post_data.get('referrer-url', None)
        if referrer_url is None and 'localhost' not in request.META.get('HTTP_REFERER', ''):
            referrer_url = request.META.get('HTTP_REFERER')
        post_data['referrer-url'] = referrer_url

        cookie = request.COOKIES
        cookie["user_agent"] = request.META.get("HTTP_USER_AGENT", "")
        cookie["user_ip"] = request.META.get("REMOTE_ADDR", "")
        # -----------------------------
        # Step 3: save lead db and CRM
        return self.save_lead(request, name, phone, email, lead_source, membership,
                              facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
                              post_data=post_data, query_dict=query_dict, order_info=order_info, cookie=cookie,
                              request_id=request_id,
                              **new_param, is_upgrade=self.check_is_upgrade(request))

    def validate_form_response(self, validate_info):
        return {
            'validate_status': validate_info['validate_status'],
            'message': validate_info['message'],
        }

    def crm_response(self, crm_id):
        return {'record_id': crm_id}

    def check_is_upgrade(self, request):
        if request.POST.get('is_upgrade') and request.POST.get('session_token') and request.POST.get('unused_money') and request.POST.get('site_code'):
            return True
        return False

    def get_unused_money(self, session_token, currency, site_code):
        headers = {
            "Content-Type": "application/json",
            "x-session-token": session_token
        }
        data = None
        url = f"{settings.PAYMENT_URL}/account/get-unused-money?currency={currency}&site_code={site_code}"
        try:
            response = requests.get(url, headers=headers, timeout=(4, 6))
            status_code = response.status_code
            if status_code == 401:
                logger.error(f"Unauthorized")
            elif status_code != 200:
                logger.error(f"Call payment server to get unused money {status_code} {response.text}")
            data = json.loads(response.content)
        except Exception as e:
            logger.warning(f'Call payment server to get unused money: {str(e)}')

        if data is not None:
            unused_money_req = data.get('total', None)
            if unused_money_req is not None:
                return unused_money_req
        return 0

    @staticmethod
    def get_catalog_json_paywall(page_id, country='vn', lang='vi'):
        url = f'{settings.BE_HOST}/product-catalog/v1/site/{page_id}/paywall?country={country.upper()}&language={lang}'
        res = requests.get(url)
        if res.status_code != 200:
            return {}
        return res.json()

    def get_prices_from_json_paywall(self, catalog_json_paywall, lang='vi', country='VN'):
        prices = {
            "version": "catalog",
            "lang": lang,
            "country": country,
            "discount_code": "",
            "currency": "usd",
            "base_prices": {},
            "discount_percent": {},
            "first_cycle_percent": {},
            "discount_prices": {},
            "first_cycle_prices": {},
            "trial_period_days": {},
            "usd": {},
            "base_usd": {},
            "interface": {
            },
            "product_type": {}
        }

        catalogs = catalog_json_paywall.get('catalogs', [])
        for item in catalogs:
            variants = item.get('variants')
            if variants is not None:
                for v in variants:
                    source_package = v['extra']['source_package']
                    prices['interface'][source_package] = v['interface']
                    prices['product_type'][source_package] = v['product_type']
                    prices['currency'] = v['currency']
                    prices['base_prices'][source_package] = v['base_price']
                    prices['discount_prices'][source_package] = v['price']
                    prices['discount_percent'][source_package] = v['discount_percent']
                    prices['first_cycle_percent'][source_package] = v['first_cycle_percent']
                    prices['first_cycle_prices'][source_package] = v['first_cycle_price']
                    prices['trial_period_days'][source_package] = v['trial_period_days']
                    prices['discount_code'] = v['code'].upper()
        # convert usd
        prices = s3.update_usd_to_product_data(prices)
        return prices

    def get_membership_info_from_catalog(self, membership, prices_catalog):
        order_description = prices_catalog['interface'].get(membership).get('package_name')
        if membership in prices_catalog['first_cycle_percent']:
            first_cycle_percent = prices_catalog['discount_percent'][membership]
        else:
            first_cycle_percent = 0

        if membership in prices_catalog['first_cycle_prices']:
            first_cycle_price = prices_catalog['first_cycle_prices'][membership]
        else:
            first_cycle_price = 0

        data = {
            'currency': prices_catalog['currency'],
            'membership': membership,
            'order_description': order_description,
            'base_price': prices_catalog['base_prices'][membership],
            'discount_percent': prices_catalog['discount_percent'][membership],
            'discount_price': prices_catalog['discount_prices'][membership],
            'first_cycle_percent': first_cycle_percent,
            'first_cycle_price': first_cycle_price,
            'order_description_short': order_description,
        }
        if 'usd' in prices_catalog:
            data['usd'] = prices_catalog['usd'][membership]
            data['base_usd'] = prices_catalog['base_usd'][membership]
        elif prices_catalog['currency'] == 'usd':
            data['usd'] = prices_catalog['discount_prices'][membership]
            data['base_usd'] = prices_catalog['base_prices'][membership]

        return data

    def get_prices_catalog(self, site_code, membership):
        catalog_json_paywall = self.get_catalog_json_paywall(site_code)
        catalog_pricing = self.get_prices_from_json_paywall(catalog_json_paywall)
        memberships = self.break_memberships(membership)

        result = {}
        list_packages = []
        order_description = ''
        membership_discount_first = {}
        for name in memberships:
            membership_discount_first = self.get_membership_info_from_catalog(name, catalog_pricing)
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

        discount_price = sum([result[name]["discount_price"] * memberships[name] for name in memberships])
        base_price = sum([result[name]["base_price"] * memberships[name] for name in memberships])
        usd = sum([result[name]["usd"] * memberships[name] for name in memberships])
        base_usd = sum([result[name]["base_usd"] * memberships[name] for name in memberships])
        discount_percent = 100 - round(discount_price * 100 / base_price) if base_price > 0 else 0
        data = {
            'currency': membership_discount_first['currency'],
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

        return data

    @staticmethod
    def redirect_url(request):
        redirect_url = 'https://vn.elsaspeak.com/'
        if not is_safe_url(redirect_url, allowed_hosts={'elsaspeak.com'}, require_https=True):
            logger.warning(f'redirect url {redirect_url} is not safe')
            redirect_url = '/'
        return redirect_url
class ExchangeCrm(View):
    def get(self, request):
        request_id = request.GET.get('id')
        n = 0
        crm_id = EXCHANGE_CRM_MEM.get(request_id) or 'working'
        while crm_id == 'working' and n < 10:
            time.sleep(1)
            crm_id = EXCHANGE_CRM_MEM.get(request_id) or 'working'
            n += 1
        if request_id in EXCHANGE_CRM_MEM:
            del EXCHANGE_CRM_MEM[request_id]
        return HttpResponse(crm_id, status=200)


class AjaxPayment(BaseLeadView):
    """
    Create CRM lead
    """

    def validate_form_response(self, validate_info):
        return JsonResponse({
            'validate_status': validate_info['validate_status'],
            'message': validate_info['message'],
        })

    def crm_response(self, crm_id):
        return JsonResponse({'record_id': crm_id})

    def save_lead(self, request, name, phone, email, lead_source, membership,
                  facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field,
                  post_data={}, query_dict={}, order_info={}, cookie={},  request_id=None,
                  **kwargs):
        user_ip = real_ip(request)
        lead = self.check_phone_submit(phone, email)
        if lead:
            self.update_lead_package(
                lead,
                membership,
                order_info=order_info,
                post_data=post_data,
                query_dict=query_dict,
                cookie=cookie,
                lead_source=lead_source,
            )
            return self.crm_response(lead.CRMID)
            # save lead to database
        lead = self.create_lead_database(name, phone, email, lead_source, membership,
                                         facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
                                         gclid_field, **{**kwargs, 'post_data': post_data, 'query_dict': query_dict,
                                         'cookie': cookie, 'order_info': order_info, 'user_ip': user_ip})
        try:
            crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
                                          post_data=post_data, query_dict=query_dict, order_info=order_info,
                                          cookie=cookie, **kwargs)
            self.web_tracking_handler(request, crm_id)
            lead.CRMID = crm_id
            try:
                lead.save()
            except:
                pass
            return self.crm_response(crm_id)
        except:
            logger.exception('create crm lead fail')
            return self.crm_response('')

    def post(self, request):
        combo = request.POST.get('combo', '')
        currency = request.POST.get('currency', '')
        membership = request.POST.get('membership')
        membership_dict_raw = request.POST.get('membership_dict')
        membership_dict = None
        if not membership and membership_dict_raw:
            try:
                membership_dict = json.loads(membership_dict_raw)
                membership = self.join_memberships(membership_dict)
            except:
                logger.warning(f'incorrect membership_dict_raw format {membership_dict_raw} from {request.path}')
        membership = membership or 'one_year_credit_premium'
        combo_obj = None
        if combo:
            combo_obj = Combo.get_combo_by_id(combo)
        if combo_obj:
            membership = combo_obj.get_multiple_membership()
            currency = combo_obj.combo_currency

        if combo_obj is None and not self.validate_membership(membership, membership_dict=membership_dict):
            return HttpResponse(json.dumps({'record_id': '', 'error': 'incorrect membership'}),
                                content_type='application/json')
        email = request.POST.get('email', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        lead_source = request.POST.get('lead_source', '')
        discount_code = request.POST.get('discount_code', self.prefix_default)

        return self.crm_handler(request, name, email, phone, membership, lead_source, discount_code, currency,
                                combo_obj=combo_obj, support_other_currencies=True)


class NewPayment(BaseLeadView):
    add_payoo_param = False
    allow_paypal = False


class NewPaymentSendo(NewPayment):
    """
        For boosting revenue
    """
    allow_paypal = False
    not_allow_cod = True


class NewPaymentSubscription(NewPayment):
    not_allow_cod = True
    allow_paypal = False


class NewPaymentDiscount(NewPayment):
    not_allow_cod = True
    allow_paypal = False
    tracking_lead = False


class NewPaymentVNAffiliate(NewPayment):
    """
        Remove paypal: money does not go to VN account
    """
    lead_source_default = 'Affiliate'
    prefix_default = 'INFVN'
    allow_paypal = False
    tracking_lead = False
    not_allow_cod = settings.AFFILIATE_NOT_ALLOW_COD
    # if settings.ELSA_STAGE != 'production':
    #     allow_paypal = True


class PaymentNonCOD(NewPayment):
    not_allow_cod = True
    allow_paypal = False


class PaymentCOD(BaseLeadView):
    http_method_names = ['get']
    get_api = 'save_cod_info'
    get_template = 'vn/thank_pay_now_payment_GET.html'

    @staticmethod
    def update_lead_address_database(record_id, address):
        try:
            Leads.objects.filter(CRMID=record_id).update(address=address)
        except Exception as e:
            logger.exception(f"Failed saving lead (id {record_id})")

    @staticmethod
    def update_lead_address_crm(*args, **kwargs):
        return zoho.update_lead_address(*args, **kwargs)

    def update_lead_cod(self, request):
        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        city = request.GET.get('city', '')
        district = request.GET.get('district', '')
        ward = request.GET.get('ward', '')
        note = request.GET.get('note', '')
        payment_method = request.GET.get('payment_method')

        if record_id:
            self.update_lead_address_database(record_id, street)
            self.update_lead_address_crm(record_id, street, date, city, district, ward)
            return payment_method
        else:
            logger.exception('cod no record id')
            raise ValueError('no record id')

    def get(self, request):
        try:
            # saving unique discount code
            cod_price_reducing_code = request.GET.get('cod_price_reducing_code', '')
            _ = DiscountSecond(cod_price_reducing_code)
            _.mark_unique_code_used(method='cod')
            # end saving unique discount code
        except:
            logger.exception('/payment GET saving unique discount code ')
        try:
            payment_method = self.update_lead_cod(request)
            country = request.GET.get('cod_country', 'VN')
            amt = request.GET.get('amt', 0)
            email = request.GET.get('email', '')
            phone = request.GET.get('phone', '')
            if phone and country == 'VN':
                format_phone = utils.SMS.format_vn_phone(phone)
                if format_phone:
                    phone = format_phone
            # if not amt and not email and not phone:
            #     try:
            #         lead_info = zoho.get_lead_by_lead_id(lead_id)
            #         json_data = json.loads(lead_info)["data"][0]
            #         amt = json_data.get('Amount', 0)
            #     except:
            #         pass
            return render(request, self.get_template, {
                "submitted_msg": "Done",
                "payment_method": payment_method,
                "method": "COD",
                "amt": amt,
                "country": country,
                "currency": "VND",
                "lead_source_config": {
                    "titok_pixel": "C9UUI5BC77UDNJM2SIKG"
                },
                "email": email,
                "phone": phone
            })
        except:
            logger.exception('/payment GET save_cod_info ')
            return HttpResponseRedirect('/')


class PaymentDeal(BaseLeadView):
    http_method_names = ['get']
    get_template = 'vn/pay_now_payment.html'
    # paypal_ID = '2PJCQ3AV6RLFA'
    allow_paypal = False
    allow_discount = True

    def get(self, request, deal_id):
        discount_code = request.GET.get('prefix', 'VNTEL').upper()
        redirect_url = self.redirect_url(request)
        if not deal_id:
            return HttpResponseRedirect(redirect_url)

        logger.info(f"User payment by Deal with deal_id: {deal_id}")
        currency = 'vnd'
        deal_info = zoho.cache_get_deal_from_deal_zoho(deal_id)

        if deal_info:
            try:
                lead_source = deal_info['Lead_Source'] or ''
                site_code = deal_info['Site_code'] or ''
                logger.info(f'User payment by Deal, deal info: {deal_info}')
                name, email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
                if stage.lower() == 'closed won' or deal_info.get('Code'):
                    return HttpResponseRedirect(redirect_url)
                if not email:
                    return HttpResponseRedirect(redirect_url)
                discount_code = deal_info.get('Discount_Code_Selling_Price') or discount_code
                if not discount_code.startswith('VN') and discount_code[-2:] != 'VN':
                    logger.warning("Invalid VN discount code for deal id %s" % deal_id)
                    return HttpResponseRedirect(redirect_url)
                combo_obj = None
                combo = deal_info.get('combo_id')
                if combo:
                    combo_obj = Combo.get_combo_by_id(combo)
                if combo_obj:
                    membership = combo_obj.get_multiple_membership()
                    currency = combo_obj.combo_currency
            except Exception:
                return HttpResponseRedirect(redirect_url)
            return self.render(request, name, email, phone, membership, lead_source, discount_code, currency, crm_id, site_code,
                               crm_type='DEAL', combo_obj=combo_obj)
        else:
            logger.warning(f"Can't get deal by deal_id: {deal_id}")
            return HttpResponseRedirect(redirect_url)


class PaymentLead(BaseLeadView):
    http_method_names = ['get']
    get_template = 'vn/pay_now_payment.html'
    # paypal_ID = '2PJCQ3AV6RLFA'
    allow_paypal = False
    allow_discount = True

    def get(self, request, lead_id):
        discount_code = request.GET.get('prefix', 'VNTEL').upper()
        redirect_url = self.redirect_url(request)

        if not lead_id:
            return HttpResponseRedirect(redirect_url)

        lead_info = zoho.cache_get_lead_by_lead_id(lead_id)

        if lead_info:
            logger.info("User payment by Lead, lead info: %s" % lead_info)
            currency = 'vnd'
            try:
                json_data = json.loads(lead_info)["data"][0]
                converted_deal = json_data.get('Converted_Deal')
                if converted_deal:
                    deal_id = converted_deal["id"]
                    return HttpResponseRedirect('/payment/payment-deal/' + str(deal_id))
                email = json_data.get('Email')
                if not email:
                    return HttpResponseRedirect(redirect_url)
                membership = zoho.get_membership(json_data)
                name = json_data['Full_Name']
                phone = json_data['Phone']
                lead_source = json_data['Lead_Source'] or ''
                site_code = json_data['Site_code'] or ''
                discount_code = json_data.get('Discount_Code_Selling_Price') or discount_code
                if not discount_code.startswith('VN') and discount_code[-2:] != 'VN':
                    logger.warning("Invalid VN discount code for lead id %s" % lead_id)
                    return HttpResponseRedirect(redirect_url)
                combo_obj = None
                combo = json_data.get('combo_id')
                if combo:
                    combo_obj = Combo.get_combo_by_id(combo)
                if combo_obj:
                    membership = combo_obj.get_multiple_membership()
                    currency = combo_obj.combo_currency
            except Exception:
                logger.exception('PaymentLead')
                return HttpResponseRedirect(redirect_url)

            return self.render(request, name, email, phone, membership, lead_source, discount_code, currency, lead_id, site_code,
                               crm_type='LEAD', combo_obj=combo_obj)
        else:
            logger.warning("can't get lead by id %s" % lead_id)
            return HttpResponseRedirect(redirect_url)


class PaymentLeadSpecial(PaymentLead):
    http_method_names = ['get']
    get_template = 'vn/pay_now_payment.html'
    discount_code = 'TLSALE'
    allow_paypal = False
    allow_discount = True

    # def get_amount(self, membership, discount_code='', currency=''):
    #     order_description, amount_order =

    # def get_first_discount_plan(self, membership, discount_code='', currency=''):
    #     _ = super(PaymentLeadSpecial, self).get_first_discount_plan(membership, discount_code='', currency='')
    #     _.update(
    #         {
    #             'discount_percent': discount_percent,
    #             'discount_price': discount_price,
    #             'usd': usd,
    #         }
    #     )
    #     return _


class AjaxVat(BaseLeadView):
    def post(self, request):
        print("CALL AJAX VAT")
        data = request.POST.dict()
        try:
            OrderVAT.update_or_create(**data)
            return HttpResponse(json.dumps({}), content_type='application/json')
        except:
            logger.exception('Add new order vat fail')
            return HttpResponse(json.dumps({}), content_type='application/json')


class AjaxCheckLead(View):
    def get(self, request):
        phone = request.GET.get('phone', '')
        lead = Leads.objects.filter(phone=phone).count() > 0
        issetsLead = False
        if lead:
            issetsLead = True
        return HttpResponse(json.dumps({'status': issetsLead}), content_type='application/json')


class CheckPayment(BaseLeadView):
    """
    API to check if a phone is already submitted and validate form
    """

    def get(self, request):
        phone = request.GET.get('phone', '')
        name = request.GET.get('name', '')
        can_payment = True
        # if self.check_phone_submit(phone):
        #     can_payment = False
        validate_info = self.validate_form(phone, name)

        return JsonResponse({
            'can_payment': can_payment,
            'validate_status': validate_info['validate_status'],
            'message': validate_info['message']
        })


class ValidatePayment(BaseLeadView):
    """
    API to validation data payment
    """

    def get(self, request):
        phone = request.GET.get('phone', '')
        name = request.GET.get('name', '')

        validate_info = self.validate_form(phone, name)

        return JsonResponse({
            'validate_status': validate_info['validate_status'],
            'message': validate_info['message']
        })


class AjaxGlobalLead(BaseLeadView):
    # TODO: /aff stops working -> refactor?
    def create_lead_global(self, crm_id, currency, country, lead_source, discount_code, membership,
                           search, email, name, phone, gclid_field):
        data = self.search_to_json(search)
        leadGlobal = LeadsGlobal(
            email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
            country=country, discount_code=discount_code, search=search[:300],
            gclid_field=gclid_field, data=data, crm_id=crm_id
        )
        try:
            logger.info(f"Sync lead to database {leadGlobal.email}")
            leadGlobal.save()
        except Exception as e:
            logger.error(f"Fail sync lead to database {str(e)}")

        return leadGlobal

    def post(self, request):
        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        lead_source = request.POST.get('lead_source', '')
        discount_code = request.POST.get('discount_code', '')
        gclid_field = request.POST.get('gclid_field', '')
        search = request.POST.get('search', self.get_referrer(request))
        currency = request.POST.get('currency', 'usd')
        country = get_ip(request)
        crm_id = request.POST.get('crm_id')
        if not crm_id:
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        self.web_tracking_handler(request, crm_id)
        lead = self.create_lead_global(crm_id, currency, country, lead_source, discount_code, membership, search, email,
                                       name, phone, gclid_field)
        return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')


class AjaxIdLead(BaseLeadView):
    def create_lead_id(self, crm_id, currency, country, lead_source, discount_code, membership,
                       search, email, name, phone, gclid_field):
        try:
            now = datetime.datetime.now()
            formatted_date = now.strftime("%Y-%m-%d")
            gsheet.post_to_id_lead(crm_id, name, email, phone, membership, discount_code, lead_source, search,
                                   formatted_date)
        except Exception as e:
            logger.error(f"Fail sync lead to database {str(e)}")

    def post(self, request):
        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        lead_source = request.POST.get('lead_source', '')
        discount_code = request.POST.get('discount_code', self.prefix_default)
        gclid_field = request.POST.get('gclid_field', '')
        search = request.POST.get('search', self.get_referrer(request))
        currency = request.POST.get('currency', 'usd')
        country = get_ip(request)
        crm_id = request.POST.get('crm_id')
        if not crm_id:
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        self.web_tracking_handler(request, crm_id)
        self.create_lead_id(crm_id, currency, country, lead_source, discount_code, membership, search, email,
                            name, phone, gclid_field)
        return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')


class ChatBotView(BaseLeadView):
    http_method_names = ['post']

    def get_query_dict(self, request):
        search = request.POST.get('search', self.get_referrer(request))
        return self.search_to_json(search)

    def post(self, request):
        try:
            token_hook = request.headers.get('Token-Hook')
            if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
                logger.warning('/api/integration-chatbotl :: Token hook is not exist')
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)
            data = request.POST.dict()
            # logger.info(f"[INVESTIGATE]_1{__class__.__name__}:::: {data}")
            if not data:
                try:
                    data = json.loads(request.body.decode('utf-8'))
                    # logger.info(f"[INVESTIGATE]_2{__class__.__name__}:::: {data}")
                except:
                    logger.warning('/api/integration-chatbot :: No data found')
                    return HttpResponse(json.dumps(
                        {'msg': "missing data"}), content_type='application/json', status=400)
            try:
                """data require to have key 'messenger_user_id"""
                # logger.info(f"[INVESTIGATE]_3{__class__.__name__}:::: {data}")
                if not data['messenger_user_id']:
                    raise KeyError('messenger_user_id')
                messenger_user_id = data['messenger_user_id']

                _phone = data.get('phone_number', '')
                phone_number = check_phone(_phone)
                email = data.get('email', '')
                email = email_validator(email)
                if not phone_number:
                    return HttpResponse(json.dumps(
                        {'msg': "Wrong phone number"}), content_type='application/json', status=400)

                name = str(data.get('last_name', '')) + ' ' + str(data.get('first_name', ''))
                package = data.get('package', 'lifetime_membership')
                amount = data.get('amount', 1995000)
                ad_id = data.get('ref', '')
                source = data.get('source', '')
                promotion = data.get('promotion', '')
                plugin = data.get('plugin', '')
                level = data.get('level', '')
                street = data.get('street', '')
                ward = data.get('ward', '')
                district = data.get('district', '')
                city = data.get('city', '')
                note = data.get('note', '')

                # Save new lead to CRM
                crm_id = zoho.create_chatbot_lead(last_name=name, phone_number=phone_number, email=email,
                                                  package=package,
                                                  amount=amount, ad_id=ad_id, source=source, promotion=promotion,
                                                  plugin=plugin, level=level, messenger_user_id=messenger_user_id,
                                                  street=street, ward=ward, district=district, city=city, note=note,
                                                  chat_type='Chatfuel'
                                                  )
                # logger.info(f"[INVESTIGATE]_4{__class__.__name__}:::: {crm_id}")
                data['name'] = name
                data['phone'] = phone_number
                data['lead_id'] = crm_id
                data['email'] = email
                # logger.info(f"[INVESTIGATE]_5{__class__.__name__}:::: {data}")
                # all data remain in data is saved to json column data
                ChatbotLead.update_or_create_with_lead(**data)
            except KeyError as e:
                msg = f'Wrong/Missing key!!!!!!!! {e}'
                logger.error(f"[INVESTIGATE]::: {msg} and data:: {data}")
                return HttpResponse(json.dumps(
                    {'msg': msg}), content_type='application/json', status=400)
            except Exception as e:
                logger.exception('/api/integration-chatbot')
                return HttpResponse(json.dumps(
                    {
                        'msg': 'Can not save to database {}'.format(e),
                    }), content_type='application/json', status=500)

            return HttpResponse(
                content=json.dumps(
                    {'msg': 'Success',
                     **data,
                     }
                ),
                content_type='application/json',
                status=200)
        except Exception as e:
            logger.exception('/api/integration-chatbot :: Server Error')
            return HttpResponse(json.dumps(
                {'msg': str(e)}), content_type='application/json', status=400)


class ChatbotManyChat(BaseLeadView):
    http_method_names = ['post']

    def get_query_dict(self, request):
        search = request.POST.get('search', self.get_referrer(request))
        return self.search_to_json(search)

    def post(self, request):
        try:
            token_hook = request.headers.get('Token-Hook')
            if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
                logger.warning('/api/manychat :: Token hook is not exist')
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)
            data = request.POST.dict()
            if not data:
                try:
                    data = json.loads(request.body.decode('utf-8'))
                except:
                    logger.warning('/api/manychat :: No data found')
                    return HttpResponse(json.dumps(
                        {'msg': "missing data"}), content_type='application/json', status=400)

            try:
                """data require to have key 'messenger_user_id"""

                if not data['messenger_user_id']:
                    raise KeyError('messenger_user_id')
                messenger_user_id = data['messenger_user_id']

                _phone = data.get('phone_number', '')
                phone_number = check_phone(_phone)
                email = data.get('email', '')
                email = email_validator(email)
                if not phone_number:
                    return HttpResponse(json.dumps(
                        {'msg': "Wrong phone number"}), content_type='application/json', status=400)

                name = str(data.get('last_name', '')) + ' ' + str(data.get('first_name', ''))
                package = data.get('package', 'lifetime_membership')
                amount = data.get('amount', 1995000)

                crm_id = zoho.create_chatbot_lead(last_name=name, phone_number=phone_number, email=email,
                                                  package=package, amount=amount, ad_id='', source='', promotion='',
                                                  plugin='', level='', messenger_user_id=messenger_user_id,
                                                  street='', ward='', district='', city='', note='',
                                                  chat_type='ManyChat'
                                                  )

                data['name'] = name
                data['phone'] = phone_number
                data['lead_id'] = crm_id
                data['email'] = email

                # all data remain in data is saved to json column data
                ChatbotLead.update_or_create_with_lead(**data)
            except KeyError as e:
                msg = f'Wrong/Missing key!!!!!!!! {e}'
                logger.error(f"[INVESTIGATE]::: {msg} and data:: {data}")
                return HttpResponse(json.dumps(
                    {'msg': msg}), content_type='application/json', status=400)
            except Exception as e:
                logger.exception('/api/integration-chatbot')
                return HttpResponse(json.dumps(
                    {
                        'msg': 'Can not save to database {}'.format(e),
                    }), content_type='application/json', status=500)

            return HttpResponse(
                content=json.dumps(
                    {'msg': 'Success',
                     **data,
                     }
                ),
                content_type='application/json',
                status=200)



        except Exception as e:
            logger.exception('/api/manychat :: Server Error')
            return HttpResponse(json.dumps(
                {'msg': str(e)}), content_type='application/json', status=400)
