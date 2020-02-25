"""
This is dedicated for providing payment pages for submitted user
It is expected to using only NewPayment views (and its child views) and remove others views
"""
import datetime
import json
import logging
import requests
import urllib
import hashlib
import uuid
import base64
import re

from django.utils.http import is_safe_url
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect, JsonResponse)

from django.utils import timezone
from django.conf import settings
from django.views.decorators.http import require_GET

from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from zohoelsa.models import Leads
# from discount.models import DiscountCode
from .baseviews import BaseLeadView, BaseView, BaseLead
from .utils import zoho, payment_portal
from helper import profile as pf
from elsawebsite.utils import ELSA_INFO
DEFAULT_PREFIX = 'TELVI'

class TestLog:
    def info(self, msg):
        print(msg)


logger = logging.getLogger('logdna')
log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
                                                                        pre_message='Visiting cookie log on pre-payment view',
                                                                        pos_message='Useful for tracking user')


@log_cookie_all_view_function
class NewPayment(BaseLeadView):
    post_template = 'vn/pay_now_payment_POST.html'
    # post_template = 'vn/payment/pay_now_discount_template.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    check_discount_url = '/check-discount'


@log_cookie_all_view_function
class NewPaymentGoogle(NewPayment):
    def get_amount(self, membership, *args, **kwargs):
        amount_order = '1965000'  # reduced 30k
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '765000'  # reduced 30k
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '439000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order


@log_cookie_all_view_function
class NewPaymentNEWYEAREVE(NewPayment):
    """
        For boosting revenue
    """
    allow_paypal = False

    def get_amount(self, membership, *args, **kwargs):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '597000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order


@log_cookie_all_view_function
class NewPaymentSendo(NewPayment):
    """
        For boosting revenue
    """
    allow_paypal = False
    not_allow_cod = True


@log_cookie_all_view_function
class NewPaymentCODBlackFriday(NewPayment):
    """
    Black Friday special prices
    For COD only
    """
    post_template = 'vn/pay_now_no_online_payment_POST.html'

    def get_amount(self, membership, *args, **kwargs):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '537000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order


class DiscountAPI(BaseView):

    # def check_price(self, data):
    #     order_description, amount_order = self.get_amount(data['membership'])
    #     if not data['price']:
    #         data['price'] = amount_order
    #     if float(amount_order) > float(data['price']):
    #         return False
    #     return True

    def update_crm(self, data):
        if data['type'] == 'LEAD':
            self.update_crm_lead(data)
        else:
            self.update_crm_deal(data)

    @staticmethod
    def update_crm_deal(data):
        # update lead to database
        zoho.update_crm_field_deal(data['crm_id'], 'Discount Code', data['voucher'])

    @staticmethod
    def update_crm_lead(data):
        # update lead to database
        try:
            # TODO: this could slow down process -> index this field or other solution
            lead = Leads.objects.get(CRMID=data['crm_id'])
            lead.discount_code = data['voucher']
            lead.save()
        except Exception as e:
            logger.exception('update lead utm_source database fail')
        zoho.update_crm_field_lead(data['crm_id'], 'Discount Code', data['voucher'])

    @staticmethod
    def check_first_price(data):
        discount_first = DiscountFirst(data['discount_code'], data['currency'])
        if discount_first.check_price(data['price'], data['membership']):
            return discount_first.get(data['membership'])['order_description']
        return False

    @staticmethod
    def bad_prie_response():
        logger.debug(f'Discount Post :: Bad price')
        return JsonResponse({
            'status_code': 'OK',
            'is_valid': False,
            'message': 'Bad price'
        })

    @staticmethod
    def code_non_exist_response():
        logger.debug(f'Discount Post :: Non-existed code')
        return JsonResponse({
            'status_code': 'OK',
            'is_valid': False,
            'message': 'Non-existed code'
        })

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        payoo_params = {}
        momo_url = {}
        if is_valid:
            if data['method'] == 'payoo':
                payoo_params = self.generate_payoo_params(new_price, order_description, data['membership'],
                                                          data['name'], data['phone'], data['email'], data['crm_id'],
                                                          data['discount_code'],
                                                          price_reducing_code=data['voucher'],
                                                          # domain='http://127.0.0.1:5000'
                                                          )
            if data['method'] == 'momo':
                momo_url = {
                    'momo_url': self.generate_momo_url(data['crm_id'], data['membership'], new_price, order_description,
                                                       data['discount_code'], data['email'], data['phone'],
                                                       data['name'],
                                                       data['type'], price_reducing_code=data['voucher'])}

        return {
            **payoo_params,
            **momo_url,
        }

    def handle(self, data):
        order_description = self.check_first_price(data)
        if not order_description:
            return self.bad_prie_response()
        discount_second = None
        if data['voucher']:
            discount_second = DiscountSecond(data['voucher'])
            if not discount_second.code:
                return self.code_non_exist_response()
        try:
            can_apply, is_valid, new_price, message = False, False, data['price'], 'Non-existed code'
            if discount_second:
                can_apply = discount_second.code.can_apply(data['method'])
                is_valid = discount_second.code.is_valid(data['discount_code'], data['currency'], data['lead_source'])
                new_price = discount_second.price(data['discount_code'], data['currency'], data['membership'])
                if data['membership'] in ('one_year_credit', 'lifetime_membership') \
                        and data['method'] in ('payoo', 'momo') and data['currency'] == 'vnd':
                    new_price = max(30000, new_price - 30000)
                if is_valid and data['crm_id']:
                    self.update_crm(data)

            return JsonResponse({
                'status_code': 'OK',
                'can_apply': can_apply,
                'is_valid': is_valid,
                'new_price': new_price,
                'message': is_valid if is_valid else message,
                **self.generate_payment_params(is_valid, new_price, order_description, data)
            })
        except ValueError as e:
            logger.debug(f'Discount Post :: Invalid code: {str(e)}')
            return JsonResponse({
                'status_code': 'OK',
                'is_valid': False,
                'message': str(e)
            })

    def post(self, request):
        logger.info(f'Discount Post :: {dict(request.POST)}')
        data = {
            'voucher': request.POST.get('voucher'),
            'discount_code': request.POST.get('discount_code'),
            'lead_source': request.POST.get('lead_source'),
            'membership': request.POST.get('membership'),
            'price': request.POST.get('price'),
            'name': request.POST.get('name', ''),
            'email': request.POST.get('email', ''),
            'phone': request.POST.get('phone', ''),
            'currency': request.POST.get('currency', 'vnd').lower(),
            'crm_id': request.POST.get('crm_id', ''),
            'type': request.POST.get('type', 'LEAD'),
            'method': request.POST.get('method', ''),
        }
        return self.handle(data)

class DiscountMultiAPI(DiscountAPI):
    def handle(self, data):
        discount_second = None
        if data['voucher']:
            discount_second = DiscountSecond(data['voucher'])
            breakpoint()
            if not discount_second.code:
                return self.code_non_exist_response()
        try:
            can_apply, is_valid, new_price, message = False, False, data['price'], 'Non-existed code'
            if discount_second:
                can_apply = discount_second.code.can_apply(data['method'])
                is_valid = discount_second.code.is_valid(data['discount_code'], data['currency'], data['lead_source'])
                new_price = discount_second.price(data['discount_code'], data['currency'], data['membership'])
                if data['membership'] in ('one_year_credit', 'lifetime_membership') \
                        and data['method'] in ('payoo', 'momo') and data['currency'] == 'vnd':
                    new_price = max(30000, new_price - 30000)
                if is_valid and data['crm_id']:
                    self.update_crm(data)

            return JsonResponse({
                'status_code': 'OK',
                'can_apply': can_apply,
                'is_valid': is_valid,
                'new_price': new_price,
                'message': is_valid if is_valid else message,
                **self.generate_payment_params(is_valid, new_price, order_description, data)
            })
        except ValueError as e:
            logger.debug(f'Discount Post :: Invalid code: {str(e)}')
            return JsonResponse({
                'status_code': 'OK',
                'is_valid': False,
                'message': str(e)
            })

class DiscountAPIPaypal(DiscountAPI):
    def generate_payment_params(self, is_valid, new_price, order_description, data):
        if is_valid:
            amt = new_price
        else:
            amt = data['price']
        crm_id = data["crm_id"]
        if not crm_id:
            crm_id = f"NONZOHO-PAYPAL-{uuid.uuid4()}"
            # lead_fake = self.create_lead_fake(order_no, data['name'], data['phone'], data['email'], data['lead_source'],
            #                                   data['membership'], extra_crmid= 'PAYPAL')

        session = payment_portal.PayPalTweak.combine_info(data['membership'], data['phone'], data['email'],
                                                          data['discount_code'], data['voucher'], data['type'],
                                                          data['name'], str(amt), data["currency"])
        order_no = payment_portal.PayPalTweak.create_order_no(crm_id, session)
        signature = payment_portal.PayPalTweak.sign(f'{amt}_{order_no}_{data["membership"]}_{data["currency"]}')
        return {
            'signature': signature,
            'order_no': order_no,
        }


@log_cookie_all_view_function
class NewPaymentDiscount(NewPayment):
    """
    This view is used for Influencers to promote their fan with discount code
    For Tracking, need to set `lead_source_default`, `prefix_default`
    utm_source need to be update to database and crm when user using discount code
    """
    post_template = 'vn/payment/pay_now_discount_template.html'
    utm_source_default = 'HANASLEXIS'  # this is first Affiliate using discount code feature
    lead_source_default = 'Affiliate'
    prefix_default = 'INFVN'

    # def get(self, request):
    # # To test
    #     return render(request, self.post_template,
    #           {
    #               'paypal_ID': 'paypal_ID',
    #               'membership': 'lifetime_membership',
    #               'name': 'Hung',
    #               'email': 'hung.vu@elsanow.io',
    #               'type': 'LEAD',
    #               'phone': '0814538798',
    #               'record_id': '3360854000042031850',
    #               'lead_source': 'LP1',
    #               'discount_code': 'LP1',
    #               'payoo_checksum': 'payoo_checksum',
    #               'order_for_payoo': 'order_for_payoo',
    #               'is_mobile': False,
    #           })


@log_cookie_all_view_function
class PaymentCOD(BaseView):
    http_method_names = ['get']
    get_api = 'save_cod_info'
    get_template = 'vn/thank_pay_now_payment_GET.html'

    def get(self, request):
        try:
            payment_method = self.update_lead_cod(request)
            return render(request, self.get_template, {"submitted_msg": "Done", "payment_method": payment_method})
        except:
            logger.exception('/payment GET save_cod_info ')
            return HttpResponseRedirect('/')


class MomoUrl(BaseLeadView):
    """
    GET: api to get momo_url
    """
    http_method_names = ['get']
    pass


class MomoUrlCustomPrice(MomoUrl):
    """
    GET: api to get momo_url with custom price
    """
    def get_momo_pay_url(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', '')
        _type = request.GET.get('type', 'LEAD')

        order_description, amount = self.get_amount(membership)
        _amount = str(request.GET.get('price', amount))
        if _amount < amount:  # only allow bigger custom price
            return 'https://elsaspeak.com'
        else:
            amount = _amount
        try:
            return self.generate_momo_url(record_id, membership, amount, order_description,
                                          discount_code, email, phone, name, _type)
        except Exception as e:
            logger.error('Exception call momo url {}'.format(e))
            return 'https://elsaspeak.com'


class MomoUrlEvent(MomoUrl):
    """
    GET: api to get momo_url with special price
    """
    @staticmethod
    def get_amount(membership, *args, **kwargs):
        amount = '1795000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount = '659000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount = '99000'
        return order_description, amount


class PayooForm(BaseLeadView):
    http_method_names = ['get']
    get_api = 'gen payoo params form'

    def get(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', '')
        _type = request.GET.get('type', 'LEAD')

        order_description, amount_order = self.get_amount(membership)
        return HttpResponse(json.dumps(self.generate_payoo_params(amount_order,
                                                                  order_description, membership, name, phone,
                                                                  email, record_id, discount_code, data_type=_type)
                                       ), content_type='application/json')


@log_cookie_all_view_function
class PaymentNonCOD(BaseLeadView):
    post_template = 'vn/pay_now_non_cod_payment_POST.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    add_payoo_param = True


class PaymentDeal(BaseLead):
    http_method_names = ['get']
    get_template = 'vn/pay_now_payment_GET.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    allow_paypal = True
    allow_discount = True

    def get(self, request, deal_id):
        redirect_url = self.redirect_url(request)
        if not deal_id:
            return HttpResponseRedirect(redirect_url)
        deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        logger.info("User payment by Deal with deal_id: %s" % deal_id)
        if deal_info:
            logger.info("User payment by Deal, deal info: %s" % deal_info)
            discount_code = 'TELVI'
            try:
                customer_info = zoho.get_info_from_contact_zoho(deal_info['Contact_Name']['id'])
                membership = 'lifetime_membership'
                if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 1 năm':
                    membership = 'one_year_credit'
                if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 6 tháng':
                    membership = 'six_months_credit'

                if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 3 tháng':
                    membership = 'three_months_credit'

                if deal_info['Package_sold'].lower() == 'khoá học nói tiếng anh elsa 1 tháng':
                    membership = 'one_month_credit'

                email = customer_info.get('Email')
                if not email:
                    return HttpResponseRedirect(redirect_url)

                name = customer_info['Full_Name']
                phone = customer_info['Phone']
                lead_source = ''

            except Exception:
                logger.exception('PaymentDeal')
                return HttpResponseRedirect(redirect_url)

            order_description, amount_order = self.get_amount(membership)
            # order_for_payoo = self.generate_payoo_order(amount_order, order_description, membership, name, phone, email,
            #                                             deal_id, discount_code)
            #
            # payoo_key = settings.PAYOO_KEY.encode()
            #
            # payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, self.get_template,
                          {
                              'paypal_ID': self.paypal_ID,
                              'membership': membership,
                              'name': name,
                              'type': 'DEAL',
                              'email': email,
                              'phone': phone,
                              'record_id': deal_id,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              # 'payoo_checksum': payoo_checksum,
                              # 'order_for_payoo': order_for_payoo,
                              **self.generate_payoo_params(amount_order, order_description, membership, name, phone,
                                                           email, deal_id,
                                                           discount_code, data_type='DEAL'),
                              'is_mobile': self.is_mobile(request),
                              'allow_discount': self.allow_discount,
                              'allow_paypal': self.allow_paypal,
                          })
        else:
            logger.warning("Can't get deal by deal_id: %s" % deal_id)
            return HttpResponseRedirect(redirect_url)


class PaymentLead(BaseLead):
    http_method_names = ['get']
    get_template = 'vn/pay_now_payment_GET.html'
    paypal_ID = '2PJCQ3AV6RLFA'
    allow_paypal = True
    allow_discount = True

    def get(self, request, lead_id):
        redirect_url = self.redirect_url(request)

        if not lead_id:
            return HttpResponseRedirect(redirect_url)

        OAUTH_TOKEN = self.get_zoho_token()
        lead_info = zoho.get_lead_by_lead_id(lead_id, OAUTH_TOKEN)
        logger.info("User payment by Lead with lead_id %s" % lead_id)
        if lead_info:
            logger.info("User payment by Lead, lead info: %s" % lead_info)
            discount_code = 'TELVI'
            try:
                json_data = json.loads(lead_info)["data"][0]
                email = json_data.get('Email')
                if not email:
                    return HttpResponseRedirect(redirect_url)
                membership = json_data['Package']
                if not membership:
                    membership = 'lifetime_membership'
                name = json_data['Full_Name']
                phone = json_data['Phone']
                memberships = json_data['Package']
                lead_source = json_data['Lead_Source']

            except Exception:
                logger.exception('PaymentLead')
                return HttpResponseRedirect(redirect_url)

            order_description, amount_order = self.get_amount(membership)
            return render(request, self.get_template,
                          {
                              'paypal_ID': self.paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'type': 'LEAD',
                              'phone': phone,
                              'record_id': lead_id,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': discount_code,
                              **self.generate_payoo_params(amount_order, order_description, membership, name, phone,
                                                           email, lead_id,
                                                           discount_code),
                              'is_mobile': self.is_mobile(request),
                              'allow_discount': self.allow_discount,
                              'allow_paypal': self.allow_paypal,
                          })

        else:
            logger.warning("can't get lead by id %s" % lead_id)
            return HttpResponseRedirect(redirect_url)


class AjaxPayment(BaseLead):
    def post(self, request):
        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        lead_source = request.POST.get('lead_source', '')
        facebook_adset = request.POST.get('facebook_adset', '')
        discount_code = request.POST.get('discount_code', self.prefix_default)
        gclid_field = request.POST.get('gclid_field', '')

        utm_source = request.POST.get('source', '')
        utm_campaign = request.POST.get('campaign', '')
        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')
        new_param = {
            'campaign_id': request.POST.get('campaign_id'),
            'adset_id': request.POST.get('adset_id'),
            'ads_id': request.POST.get('ad_id'),
        }
        email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email) else email
        validate_info = self.validate_form(phone, name)
        if not validate_info['status']:
            return JsonResponse({
                'validate_status': validate_info['status'],
                'message': validate_info['message']
            })
        logger.info("{} purchased {} from {} through facebook_adset {} with discount_code {}. Campaign: {}".format(email,
                    membership, utm_source, facebook_adset, discount_code, utm_campaign))

        lead = self.check_phone_submit(phone, lead_source)
        if lead:
            self.update_lead_package(lead, membership)
            return HttpResponse(json.dumps({'record_id': lead.CRMID}), content_type='application/json')
            # save lead to database
        lead = self.create_lead_database(name, phone, email, lead_source, membership,
                                         facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
                                         gclid_field, **new_param)
        try:
            crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
                                          facebook_adset, utm_source, utm_campaign, utm_content, utm_term, gclid_field, **new_param)
            lead.CRMID = crm_id
            try:
                lead.save()
            except:
                pass
            return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')
        except:
            logger.exception('Add new lead to crm fail')
            return HttpResponse(json.dumps({'record_id': ''}), content_type='application/json')


class AjaxCheckLead(View):
    def get(self, request):
        phone = request.GET.get('phone', '')
        lead = Leads.objects.filter(phone=phone).last()
        issetsLead = False
        if lead:
            issetsLead = True
        return HttpResponse(json.dumps({'status': issetsLead}), content_type='application/json')


class CheckPayment(BaseView):
    """
    API to check if a phone is already submitted and validate form
    """
    def get(self, request):
        phone = request.GET.get('phone', '')
        name = request.GET.get('name', '')
        can_payment = True
        if self.check_phone_submit(phone):
            can_payment = False
        validate_info = self.validate_form(phone, name)

        return JsonResponse({
                'can_payment': can_payment,
                'validate_status': validate_info['status'],
                'message': validate_info['message']
            })


class ValidatePayment(BaseView):
    """
    API to validation data payment
    """
    def get(self, request):
        phone = request.GET.get('phone', '')
        name = request.GET.get('name', '')

        validate_info = self.validate_form(phone, name)

        return JsonResponse({
                'validate_status': validate_info['status'],
                'message': validate_info['message']
            })


class QuantityPayment(BaseView):
    def get(self, request):
        lead_source = request.GET.get('lead_source', 'QUANTITY')
        member_quantity = request.GET.get('member_quantity', '{"lifetime_membership":"1"}')
        member_quantity_json = json.loads(member_quantity)
        prefix = DEFAULT_PREFIX
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info(f"User visit landing page from adset: {facebook_adset} - "
                    f"source: {source} - campaign: {campaign} - term: {term} - content: {content}")
        params_dict = { "facebook_adset": facebook_adset,
                        "source": source,
                        "campaign": campaign,
                        "content": content,
                        "term": term,
                        "member_quantity": member_quantity_json,
                        # -----------------------------
                        'campaign_id': request.GET.get('campaign_id'),
                        'adset_id': request.GET.get('adset_id'),
                        'ad_id': request.GET.get('ads_id'),
                        # -----------------------------
                        "discount_code": prefix,
                        "lead_source": lead_source,
                        'elsa_info': ELSA_INFO
                    }
        return render(request, template_name='vn/quantity_payment/option-1.html', context=params_dict)
