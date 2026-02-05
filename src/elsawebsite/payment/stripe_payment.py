import base64
import datetime
import json
import logging
import time
import uuid
from urllib import parse
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.template.loader import get_template
from django.views import View

from elsawebsite.discount_plan import DiscountFirst
from elsawebsite.payment.base import BasePayment, validate_membership_decorator

from api.models import SuccessPayment
from configuration.data import get_elsa_info, configuration
from elsawebsite.utils import payment_portal, get_ip, get_country
from elsawebsite.utils import email as email_sender
from elsawebsite.utils.payment_portal import StripeSubTweak, StripeOnetimeTweak, encrypt_order_email_md5
from elsawebsite.landing_views import BaseLandingView

logger = logging.getLogger(__name__)


class BaseStripePayment(BasePayment):
    email_template_folder = 'emails'
    to_email = 'cs@elsanow.io'

    def send_email_sub_stripe(self, name, to_email, template, subject, **kwargs):
        try:
            plaintext = get_template(f'{self.email_template_folder}/{template}.txt')
            htmly = get_template(f'{self.email_template_folder}/{template}.html')

            d = {
                'name': name,
                'customer_email': to_email,
                **kwargs,
            }

            subject, from_email = subject, settings.EMAIL_HOST_USER
            to_list = [parse.unquote(to_email), self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            email_sender.send_mail_v2_async(to_list, subject, text_content, html_content)
        except Exception as e:
            logger.exception("Send Email failed")


@validate_membership_decorator
class StripeSubOrder(BaseStripePayment):
    http_method_names = ['get']

    def get(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', '')
        currency = request.POST.get('currency', '')
        _type = request.GET.get('type', 'LEAD')
        lead_source = request.GET.get('lead_source', '')
        session_token = request.GET.get('session_token', '')
        pay_with_account = request.GET.get('pay_with_account', '')

        if not record_id:
            record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"

        try:
            order_description, amount_order = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)

            user_token = ''
            extra_info = {
                'token': session_token,
                'pay_with_account': pay_with_account,
                'country': get_country(request),
                'language': request.LANGUAGE_CODE
            }

            if pay_with_account == 'true':
                msg = f"{session_token} {int(time.time())}"
                base64_bytes = base64.b64encode(msg.encode('ascii'))
                user_token = base64_bytes.decode('ascii')

            obj = {
                'order_id': payment_portal.generate_stripe_sub_order(amount_order,
                                                                    order_description,
                                                                    membership,
                                                                    name,
                                                                    phone,
                                                                    email,
                                                                    record_id,
                                                                    discount_code,
                                                                    data_type=_type,
                                                                    lead_source=lead_source,
                                                                    extra_info=extra_info),
                'user_token': user_token,
            }
            return HttpResponse(json.dumps(obj), content_type='application/json')
        except Exception as e:
            raise e


def get_sub_payment_type(event):
    payment_type = ''
    if event in ["1stPaymentAfterFreeTrial", "NewSubscription"]:
        payment_type = '1stPayment'
    elif event == 'Refunded':
        payment_type = 'Refunded'
    elif event == 'Renewal':
        payment_type = 'Renewal'

    return payment_type


def get_onetime_payment_type(event):
    payment_type = ''
    if event == 'Succeeded':
        payment_type = 'OnetimePayment'
    elif event == 'Refunded':
        payment_type = 'Refunded'

    return payment_type


# @log_api_method
class StripeSubNotify(BaseStripePayment):
    _default_currency = 'usd'
    _tweak = StripeSubTweak
    _method = settings.STRIPE_METHOD

    @staticmethod
    def get_stripe_discount_percent(discount_code, currency, amount, membership):
        try:
            price = DiscountFirst(discount_code, currency).get(membership)
            if amount == price.get('first_cycle_price', 0):
                return price.get('first_cycle_percent', 0)
            elif amount == price.get('discount_price', 0):
                return price.get('discount_percent', 0)
            else:
                return 0
        except:
            logger.exception('get_discount_info')
            return 0

    def get_bogo_email_template(self, product_type):
        if product_type == 'premium':
            # TODO: update premium template
            subject = 'Welcome to ELSA Premium'
            template = 'voucher-en-premium'
        else:
            subject = 'Welcome to ELSA Pro'
            template = 'voucher-en'
        return subject, template

    def success_payment_stripe_sub(self, order_no, crm_id, _type, customer_name, customer_country, customer_email,
                                   phone, lead_source, discount_code, price_reducing_code, membership, quantity,
                                   amount, currency, device, method, payment_info, event, language='', **kwargs):
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
        if currency.lower() == 'vnd':
            vnd_amount = amount
        else:
            vnd_amount = self.convert_usd_to_vnd(usd_amount)

        discount_percent = self.get_stripe_discount_percent(discount_code, currency, amount, membership)
        _membership_amount = usd_amount
        package_dict = {
            membership: {
                'quantity': quantity,
                'amount': amount,
                'currency': currency,
                'vouchers': [f'{membership} stripe subscription'],  # for subscription we dont need voucher
                'usd': usd_amount,
                'usd_ratio': ratio
            }
        }
        if event in ["1stPaymentAfterFreeTrial", "NewSubscription"]:
            if event == 'NewSubscription' and  discount_code.lower().startswith('bogosa'):
                voucher_dict_bogo = self.gen_voucher_bogosa(membership, quantity, discount_code)
                voucher_list_bogo = self.list_from_dict(voucher_dict_bogo)
                voucher_list = [f'{membership} SA and ELSA bundle stripe subscription'] + voucher_list_bogo
                self.send_email_bogosa(customer_name, customer_email, voucher_list_bogo, discount_code, customer_country)
            elif event == 'NewSubscription' and discount_code.lower().startswith('bogo1ysa'):
                voucher_dict_bogo = self.gen_voucher_bogo(membership, quantity, discount_code)
                voucher_list_bogo = self.list_from_dict(voucher_dict_bogo)
                voucher_list = [f'{membership} stripe subscription'] + voucher_list_bogo
                self.send_email_custom_template(customer_name, customer_email, voucher_list_bogo, discount_code,
                                                customer_country,
                                                email_text_template_file='emails/bogo/bogo1ysa-en.txt',
                                                email_html_template_file='emails/bogo/bogo1ysa-en.html',
                                                subject='Welcome to ELSA Pro and Elsa Speech Analyzer')
            else:
                voucher_dict_bogo = self.gen_voucher_bogo(membership, quantity, discount_code, method=self._method)
                voucher_list_bogo = self.list_from_dict(voucher_dict_bogo, add_membership_info=True, lang='en')
                if len(list(voucher_dict_bogo.keys())) > 0:
                    # subject, email_template = self.get_bogo_email_template(kwargs.get('product_type'))
                    if discount_code.lower().startswith('bogostu1y') or discount_code.lower().startswith('smbogo'):
                        self.send_email_custom_template(customer_name, customer_email, voucher_list_bogo, discount_code,
                                                        customer_country,
                                                        email_text_template_file=f'emails/bogo/bogo-student-en.txt',
                                                        email_html_template_file=f'emails/bogo/bogo-student-en.html',
                                                        subject='Your Premium Upgrade + 2 Free Gift Codes Inside!')
                    else:
                        self.send_email_custom_template(customer_name, customer_email, voucher_list_bogo, discount_code,
                                                        customer_country,
                                                        email_text_template_file=f'emails/bogo/bogo-en.txt',
                                                        email_html_template_file=f'emails/bogo/bogo-en.html',
                                                        subject='Thanks for Your BOGO Purchase: Activate Voucher Inside')
                    # self.send_email(customer_name, customer_email, voucher_list_bogo, discount_code, customer_country)
                    for name in voucher_dict_bogo:
                        if name not in package_dict:
                            package_dict[name] = {
                                'quantity': 1,
                                'price': 0,
                                'amount': 0,
                                'currency': currency,
                                'vouchers': voucher_dict_bogo[name],
                                'usd': 0,
                                'usd_ratio': 1
                            }
                        else:
                            package_dict[name]['vouchers'] += voucher_dict_bogo[name]
                voucher_list = [f'{membership} stripe subscription'] + voucher_list_bogo
        elif event == 'Refunded':
            # amount negative already
            # package_dict[membership]['amount'] = -amount
            # package_dict[membership]['usd'] = -usd_amount
            package_dict[membership]['vouchers'] = [f'{membership} stripe refunded']
            voucher_list = [f'{membership} stripe refunded']
        else:
            voucher_list = [f'{membership} stripe subscription']
        self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
                                         membership, _membership_amount, formatted_date=formatted_date, device=device,
                                         price_reducing_code=price_reducing_code, method=method,
                                         lead_source=lead_source, package_dict=package_dict, worksheet=2,
                                         country=customer_country, language=language,
                                         payment_type=get_sub_payment_type(event))
        self.post_to_gsheet_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
                                   membership, _membership_amount, formatted_date=formatted_date, device=device,
                                   price_reducing_code=price_reducing_code, method=method, lead_source=lead_source,
                                   package_dict=package_dict, country=customer_country, language=language, )
        notification_data = kwargs.get('notification_data', {})
        _email = email_sender.hidden_email(customer_email)
        self.save_payment(crm_id, lead_source, method.lower(),
                          user_info={'name': customer_name, 'email': _email, 'phone': phone,
                                     'type': _type, 'country': customer_country, 'language':language},
                          payment_info={'data': payment_info, 'notification_data': notification_data,
                                        'web_order_no': order_no,
                                        'event': event,
                                        'stripe_payment_id': notification_data.get('data', {}).get('order_id', '')
                                        },
                          discount_info={'voucher': voucher_list, 'membership': membership,
                                         'amount': amount, 'currency': currency,
                                         'discount_code': discount_code,
                                         'price_reducing_code': price_reducing_code,
                                         'vnd': vnd_amount,
                                         'usd': usd_amount,
                                         'usd_ratio': ratio,
                                         },
                          campaign_info={},
                          package_dict=package_dict)

    def get_order_no(self, _id):
        # unique id on dynamodb table
        return self._tweak.build_order_no(_id)

    def get(self, request):
        page_template = 'pages/payment/thank-you-stripe.html'
        is_trial = request.GET.get('is_trial', False) == 'true'
        return render(request, page_template, {
            'environ': settings.ENVIRON,
            'is_trial': is_trial,
            'method': 'stripe',
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', '').upper(),
        })

    def get_email_confirmation_template(self, event, product_type):
        subject, template = '', ''
        mapp = {
            'premium': 'ELSA Premium',
            'nova_premium': 'ELSA Premium',
            'bundle_elsa_professional': 'ELSA Premium',
            'elsa_pro': 'ELSA Pro',
            'elsa_speak': 'ELSA Pro',
            'bundle_elsa_pre_pro': 'ELSA Pro',
            'speech_analyzer': 'Speech Analyzer',
            'ai_role_play': 'AI Role Play',
            'ai_role_play_sa': 'ELSA AI & Speech Analyzer',
            'combo_elsa_pro_ai_role_play_sa': 'Lifetime Pro + Conversation Bundle combo'
        }
        if event == 'TrialStarted':
            subject = f'Welcome to {mapp.get(product_type, "ELSA Pro")} 7-Day Trial!'
            if 'premium' in product_type:
                template = 'stripe-purchase/premium-trial'
            else:
                template = 'stripe-purchase/pro-trial'
        elif event == 'NewSubscription':
            subject = f'Welcome to {mapp.get(product_type, "ELSA Pro")} family!'
            if 'premium' in product_type or 'professional' in product_type:
                template = 'stripe-purchase/premium-sub'
            elif product_type == 'ai_role_play_sa':
                template = 'stripe-purchase/cb'
                subject = 'Lifetime Access Granted: Conversation Bundle Unlocked!'
            elif product_type == 'combo_elsa_pro_ai_role_play_sa':
                template = 'stripe-purchase/lifetime-cb-combo'
                subject = 'Lifetime Access Granted: Lifetime Pro + Conversation Bundle Combo Unlocked!'
            else:
                template = 'stripe-purchase/pro-sub'
        return subject, template

    def post(self, request):
        body = json.loads(request.body.decode('utf-8'))
        logger.info(f'[StripeSubNotify] {body}')
        event = body.get('event', '')
        data = body.get('data', {})
        payment_request_id = data.get('order_id')
        if not payment_request_id:
            logger.warning(f'notify sub stripe missing order_id {body} -> skip')
            return HttpResponse(f'Missing order_id', status=400)
        payment_info = {}
        quantity = data.get('quantity') or 1
        device = ''
        method = self._method
        phone = ''
        amount = data.get('revenue') or data.get('amount')
        currency = data.get('currency') or self._default_currency
        status = data.get('status')
        next_bill = data.get('next_bill')
        start = data.get('start')
        order_no = self.get_order_no(payment_request_id)
        all_data = self._tweak.get_all_data(order_no)
        product_type = data.get('product_type')
        try:
            payment_info, extra, order_data = all_data['order_info'], all_data['extra'] or {}, all_data.get('data', {})
        except:
            logger.warning(f're-new cases: order_no {order_no} missing country, language request body: {body}')
            payment_info = self._tweak.get_user_info(order_no)
            extra = {}
            order_data = {}
        if order_data and order_data.get('crm_id'):  # new way (not work for renew cases - old data)
            name = order_data.get('name', '')
            crm_id = order_data.get('crm_id', '')
            membership = order_data.get('membership', '')
            discount_code = order_data.get('discount_code', '')
            price_reducing_code = order_data.get('price_reducing_code', '')
            c_email = order_data.get('email', '')
            phone = order_data.get('phone', '')
            lead_source = order_data.get('lead_source', '')
            data_type = order_data.get('data_type', '')
        elif len(payment_info) > 1:  # old way
            try:
                crm_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source, *args = \
                    payment_info
            except:
                raise ValueError(f'Unpack payment info fail:'
                                 f' crm_id, membership, phone, c_email, discount_code, price_reducing_code, '
                                 f'data_type, name, lead_source = {payment_info} \n'
                                 f'payment_request_id: {payment_request_id} \n'
                                 f'order_no: {order_no} \n'
                                 f'Data post: {body}')
        else:
            logger.warning(f'Not Found stripe sub order: {body}')
            name = data.get('payment_method', {}).get('name', '')
            crm_id = data.get('order_id', '')
            membership = data.get('extra', {}).get('source_package', '')
            discount_code = data.get('extra', {}).get('code', '').upper()
            price_reducing_code = ''
            c_email = 'cs@elsanow.io'
            phone = ''
            lead_source = ''
            data_type = 'LEAD'

        customer_email = c_email
        customer_name = name
        subject, template = self.get_email_confirmation_template(event, product_type)
        if template:
            if event == 'TrialStarted':
                # subject = 'Your Free Trial to Elsa Pro starts now!'
                # template = 'sub-stripe-trial'
                alternative_start_date = datetime.datetime.utcnow()
                alternative_next_billing_date = alternative_start_date + relativedelta(days=+7)

                if data.get('interval_type') == 'year' and data.get('interval_count'):
                    if data.get('interval_count') == 1:
                        membership_name = 'annual'
                    else:
                        membership_name = f"{data.get('interval_count')}-year"
                elif data.get('interval_type') == 'month' and data.get('interval_count'):
                    membership_name = f"{data.get('interval_count')}-month"
                else:
                    if membership.startswith('one_year'):
                        membership_name = 'annual'
                    elif membership.startswith('two_years'):
                        membership_name = '2-year'
                    elif membership.startswith('six_months'):
                        membership_name = '6-month'
                    elif membership.startswith('three_months'):
                        membership_name = '3-month'
                    elif membership.startswith('one_month'):
                        membership_name = '1-month'
                    else:
                        membership_name = '1-day'

                self.send_email_sub_stripe(customer_name, customer_email, template, subject,
                                           **{'membership': membership, 'membership_name': membership_name,
                                              'product_type': product_type,
                                              'start_trial_date': alternative_start_date.strftime("%B %d, %Y"),
                                              'end_trial_date': alternative_next_billing_date.strftime("%B %d, %Y")})
            elif event == 'NewSubscription':
                # subject = 'ELSA Pro Purchase Confirmation'
                # template = 'sub-stripe-new'
                alternative_start_date = datetime.datetime.utcnow()
                if data.get('interval_type') == 'year' and data.get('interval_count'):
                    alternative_next_billing_date = alternative_start_date + relativedelta(years=data.get('interval_count'))
                elif data.get('interval_type') == 'month' and data.get('interval_count'):
                    alternative_next_billing_date = alternative_start_date + relativedelta(months=data.get('interval_count'))
                else:
                    if membership.startswith('one_year'):
                        alternative_next_billing_date = alternative_start_date + relativedelta(years=+1)
                    elif membership.startswith('two_years'):
                        alternative_next_billing_date = alternative_start_date + relativedelta(years=+2)
                    elif membership.startswith('six_months'):
                        alternative_next_billing_date = alternative_start_date + relativedelta(months=+6)
                    elif membership.startswith('three_months'):
                        alternative_next_billing_date = alternative_start_date + relativedelta(months=+3)
                    elif membership.startswith('one_month'):
                        alternative_next_billing_date = alternative_start_date + relativedelta(months=+1)
                    else:
                        alternative_next_billing_date = alternative_start_date + relativedelta(days=+1)

                self.send_email_sub_stripe(customer_name, customer_email, template, subject,
                                           **{'membership': membership,
                                               'currency': currency,
                                              'product_type': product_type,
                                              'next_bill_date': alternative_next_billing_date.strftime("%B %d, %Y"),
                                              'start_date': alternative_start_date.strftime("%B %d, %Y")})

        if event in ["1stPaymentAfterFreeTrial", "NewSubscription", "Renewal", "Refunded"]:
            if status == 'active' or event in ["Refunded"]:
                country = extra.get('country', '')
                language = extra.get('language', '')
                self.success_payment_stripe_sub(order_no, crm_id, data_type, customer_name, country,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                amount, currency.lower(),
                                                device, method, payment_info, event, language=language,
                                                product_type=product_type,
                                                notification_data=body)

        encrypt_order_email_md5(order_no, self._tweak)
        return HttpResponse(json.dumps(body), content_type='application/json')


@validate_membership_decorator
class StripeOnetimeOrder(BaseStripePayment):
    default_currency = 'usd'

    def post(self, request):
        device = ''
        voucher = ''
        membership = request.POST.get('membership', '')
        c_email = request.POST.get('email', '')
        crm_id = request.POST.get('crm_id', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        discount_code = request.POST.get('discount_code', '')
        currency = request.POST.get('currency', self.default_currency)
        _type = request.POST.get('type', 'LEAD')
        lead_source = request.POST.get('lead_source', '')
        session_token = request.POST.get('session_token', '')
        pay_with_account = request.POST.get('pay_with_account', '')
        order_no = request.POST.get('order_no', '')

        if not crm_id:
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        order_description, amount_order = self.get_first_discount_amount_and_description(membership,discount_code=discount_code, currency=currency)

        user_token = ''
        extra_info = {
            'token': session_token,
            'pay_with_account': pay_with_account,
            'country': get_country(request),
            'language': request.LANGUAGE_CODE
        }

        if pay_with_account == 'true':
            msg = f"{session_token} {int(time.time())}"
            base64_bytes = base64.b64encode(msg.encode('ascii'))
            user_token = base64_bytes.decode('ascii')

        json_data = {
            'discount_code': discount_code,
            'crm_id': crm_id,
            'user_token': user_token
        }

        if order_no:
            payment_info = payment_portal.StripeOnetimeTweak.get_user_info(order_no)
            if payment_info:
                json_data['order_no'] = order_no
                return json_data
        json_data['order_no'] = payment_portal.generate_stripe_onetime_order(amount_order, order_description,
                                                                             membership, name, phone, c_email, crm_id,
                                                                             discount_code, currency, data_type=_type,
                                                                             lead_source=lead_source,
                                                                             extra_info=extra_info)

        return JsonResponse({
            'status_code': 'OK',
            'can_apply': True,
            'is_valid': True,
            'new_price': amount_order,
            'actual_amount': amount_order,
            'message': 'OK',
            **json_data
        })


# @log_api_method
class StripeNotify(BaseStripePayment):
    _tweak = StripeOnetimeTweak
    _method = settings.STRIPE_METHOD

    @staticmethod
    def get_name(customer_country):
        if customer_country == 'VN':
            return 'quý khách hàng'
        elif customer_country == 'JP':
            return ''
        elif customer_country == 'TH':
            return ''
        else:
            return 'Sir/Madam'

    def check_vouchers(self, order_no):
        is_redeemed = False
        voucher_list = []
        voucher_created = False
        auto_redeem_failed = False
        crm_id = order_no.replace(self._method, '')
        discount_info = {}
        lead_source = ''
        try:
            if crm_id != '':
                data = SuccessPayment.get(crm_id=crm_id)
                if data is not None:
                    is_redeemed = True
                    voucher_created = True
                    discount_info = data.discount_info
                    voucher_list = discount_info.get('voucher')
                    lead_source = data.lead_source
        except Exception as e:
            logger.exception(f'StripeNotify check_vouchers {str(e)}')
            pass

        return voucher_created, voucher_list, is_redeemed, auto_redeem_failed, discount_info, lead_source

    def get(self, request):
        page_template = 'pages/payment/thank-you-stripe.html'
        is_check_voucher = request.GET.get('is_check_voucher', '0')
        order_no = request.GET.get('order_id', '')
        is_trial = False  # one-time

        voucher_created, voucher_list, is_redeemed, auto_redeem_failed, discount_info, lead_source = \
            self.check_vouchers(order_no)

        # ajax call
        if is_check_voucher == '1':
            return HttpResponse(json.dumps({
                "voucher_created": voucher_created,
                "voucher_list": voucher_list,
                "auto_redeem_failed": auto_redeem_failed,
                "is_redeemed": is_redeemed,
                "lead_source": lead_source,
                "order_id": order_no,
            }), content_type='application/json')

        return render(request, page_template, {
            "is_onetime": True,
            "voucher_created": voucher_created,
            "voucher_list": voucher_list,
            "auto_redeem_failed": auto_redeem_failed,
            "is_redeemed": is_redeemed,
            'environ': settings.ENVIRON,
            "method": "stripe",
            "is_trial": is_trial,
            "amt": request.GET.get('amount', 0),
            "currency": request.GET.get('currency', '').upper(),
            "discount_info": discount_info,
            "lead_source": lead_source,
            "order_id": order_no,
        })

    def post(self, request):
        body = json.loads(request.body.decode('utf-8'))
        logger.info(f'[StripeNotify] {body}')

        event = body.get('event', '')
        if event == 'Succeeded' or event == 'Refunded':
            data = body.get('data', {})
            product_type = data.get('product_type', '')
            order_no = data.get('order_id', '')
            try:
                # payment_info = self._tweak.get_user_info(order_no)
                all_data = self._tweak.get_all_data(order_no)
                payment_info, extra, order_data = all_data['order_info'], all_data['extra'] or {}, all_data.get('data', {})
                if order_data and order_data.get('crm_id'):  # new way
                    name = order_data.get('name', '')
                    crm_id = order_data.get('crm_id', '')
                    membership = order_data.get('membership', '')
                    discount_code = order_data.get('discount_code', '')
                    price_reducing_code = order_data.get('price_reducing_code', '')
                    c_email = order_data.get('email', '')
                    phone = order_data.get('phone', '')
                    lead_source = order_data.get('lead_source', '')
                    data_type = order_data.get('data_type', '')
                elif payment_info:  # old way
                    membership, phone, c_email, discount_code, price_reducing_code, data_type, name, amount, currency, \
                    lead_source, crm_id, *args = payment_info
                else:
                    raise ValueError(f'Not Found stripe onetime order: {body}')
                quantity = 1
                device = ''
                # get amount / currency from webhook
                amount = float(data.get('revenue') or data.get('amount'))
                currency = data.get('currency')
                discount_percent = self.get_discount_percent(discount_code, currency, amount, str(membership))
                ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
                formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
                package_dict = {}
                voucher_list = []
                if event == 'Succeeded':
                    voucher_dict = self.gen_voucher_bogo(membership, quantity, discount_code, method=self._method)
                    voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
                    if len(list(voucher_dict.keys())) > 0:
                        if name == '':
                            name = self.get_name('')
                        # self.send_email(name, c_email, voucher_list, discount_code, '', method=self._method)
                        if discount_code.lower().startswith('bogostu1y') or discount_code.lower().startswith('smbogo'):
                            self.send_email_custom_template(name, c_email, voucher_list, discount_code,
                                                            '',
                                                            email_text_template_file=f'emails/bogo/bogo-student-en.txt',
                                                            email_html_template_file=f'emails/bogo/bogo-student-en.html',
                                                            subject='Your Premium Upgrade + 2 Free Gift Codes Inside!')
                        else:
                            self.send_email_custom_template(name, c_email, voucher_list, discount_code, '',
                                                            email_text_template_file=f'emails/bogo/bogo-en.txt',
                                                            email_html_template_file=f'emails/bogo/bogo-en.html',
                                                            subject='Thanks for Your BOGO Purchase: Activate Voucher Inside')

                    package_dict = {
                        membership: {
                            'quantity': quantity,
                            'amount': amount,
                            'currency': currency,
                            'vouchers': [f'{membership} onetime stripe payment'],
                            'usd': usd_amount,
                            'usd_ratio': ratio
                        }
                    }
                    for name in voucher_dict:
                        if name not in package_dict:
                            package_dict[name] = {
                                'quantity': 1,
                                'price': 0,
                                'amount': 0,
                                'currency': currency,
                                'vouchers': voucher_dict[name],
                                'usd': 0,
                                'usd_ratio': 1
                            }
                        else:
                            package_dict[name]['vouchers'] += voucher_dict[name]
                    voucher_list = [f'{membership} onetime stripe payment'] + voucher_list
                elif event == 'Refunded':
                    package_dict = {
                        membership: {
                            'quantity': quantity,
                            'amount': amount,
                            'currency': currency,
                            'vouchers': [f'{membership} onetime stripe refunded'],
                            'usd': usd_amount,
                            'usd_ratio': ratio
                        }
                    }
                    voucher_list = [f'{membership} onetime stripe refunded']
                country = extra.get('country', '')
                language = extra.get('language', '')
                self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, c_email, discount_code,
                                                 membership, usd_amount, formatted_date=formatted_date, device=device,
                                                 method=self._method, package_dict=package_dict,
                                                 lead_source=lead_source, worksheet=2,
                                                 country=country, language=language,
                                                 payment_type=get_onetime_payment_type(event))
                self.post_to_gsheet_global(order_no, discount_percent, voucher_list, c_email, discount_code,
                                           membership, usd_amount, formatted_date=formatted_date, device=device,
                                           method=self._method, package_dict=package_dict, lead_source=lead_source,
                                           country=country, language=language,)
                _email = email_sender.hidden_email(c_email)
                self.save_payment(crm_id=crm_id, lead_source=lead_source, method=self._method,
                                  user_info={'email': _email, 'country': country, 'language': language},
                                  payment_info={'data': payment_info,
                                                'notification_data': body,
                                                'web_order_no': order_no,
                                                'event': event,
                                                'stripe_payment_id': order_no
                                                },
                                  discount_info={'voucher': voucher_list, 'membership': membership,
                                                 'amount': amount, 'currency': currency,
                                                 'usd': usd_amount,
                                                 'usd_ratio': ratio,
                                                 'discount_code': discount_code,
                                                 'price_reducing_code': price_reducing_code},
                                  campaign_info={},
                                  package_dict=package_dict)
                if event == 'Succeeded':
                    alternative_start_date = datetime.datetime.utcnow()
                    if data.get('interval_type') == 'year' and data.get('interval_count'):
                        alternative_end_date = alternative_start_date + relativedelta(years=data.get('interval_count'))
                    elif data.get('interval_type') == 'month' and data.get('interval_count'):
                        alternative_end_date = alternative_start_date + relativedelta(months=data.get('interval_count'))
                    else:
                        if membership.startswith('one_year'):
                            alternative_end_date = alternative_start_date + relativedelta(years=+1)
                        elif membership.startswith('two_years'):
                            alternative_end_date = alternative_start_date + relativedelta(years=+2)
                        elif membership.startswith('six_months'):
                            alternative_end_date = alternative_start_date + relativedelta(months=+6)
                        elif membership.startswith('three_months'):
                            alternative_end_date = alternative_start_date + relativedelta(months=+3)
                        elif membership.startswith('one_month'):
                            alternative_end_date = alternative_start_date + relativedelta(months=+1)
                        else:
                            alternative_end_date = alternative_start_date + relativedelta(days=+1)
                    subject = 'ELSA Pro+Speech Analyzer Purchase Confirmation'
                    package_name = 'ELSA Pro+Speech Analyzer'
                    try:
                        package_name = self.get_package_name(membership)
                    except:
                        logger.exception('get_package_name')
                    # template = 'onetime-stripe-en'
                    # write code if string package_name includes Lifetime string change subject to Lifetime Access Granted
                    mapp = {
                        'premium': 'Elsa Premium',
                        'nova_premium': 'Elsa Premium',
                        'bundle_elsa_professional': 'Elsa Premium',
                        'elsa_pro': 'Elsa Pro',
                        'elsa_speak': 'Elsa Pro',
                        'bundle_elsa_pre_pro': 'Elsa Pro',
                        'speech_analyzer': 'Speech Analyzer',
                        'ai_role_play': 'AI Role Play',
                        'ai_role_play_sa': 'ELSA AI & Speech Analyzer'
                    }
                    if 'lifetime' in membership:
                        subject = f'Lifetime Access Granted: Welcome to {mapp.get(product_type, "ELSA Pro")} family!'
                        template = 'stripe-purchase/pro-lifetime'
                    else:
                        subject = f'Welcome to {mapp.get(product_type, "ELSA Pro")} family!'
                        template = 'stripe-purchase/pro-onetime'
                    # if product_type == 'premium' or product_type == 'ai_role_play_sa':
                        # template = 'premium/en'
                    if 'premium' in product_type or 'professional' in product_type:
                        template = 'stripe-purchase/premium-onetime'
                    elif product_type == 'ai_role_play_sa':
                        template = 'stripe-purchase/cb'
                        subject = 'Lifetime Access Granted: Conversation Bundle Unlocked!'
                    elif product_type == 'combo_elsa_pro_ai_role_play_sa':
                        template = 'stripe-purchase/lifetime-cb-combo'
                        subject = 'Lifetime Access Granted: Lifetime Pro + Conversation Bundle Combo Unlocked!'
                    self.send_email_sub_stripe(name, c_email, template, subject,
                                               **{
                                               'product_type': product_type,
                                               'package_name': package_name,
                                               'membership': membership,
                                               'start_date': alternative_start_date.strftime("%B %d, %Y"),
                                               'end_date': alternative_end_date.strftime("%B %d, %Y")
                                           })
            except Exception as e:
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'Stripe Notify Error', f'Error: {e}')
                logger.exception(f'StripeNotify {str(e)}')
                pass
            encrypt_order_email_md5(order_no, self._tweak)
        return HttpResponse(json.dumps(body), content_type='application/json')


class StripeCheckout(BaseLandingView):
    def get(self, request):
        universal_signin_data = request.session.get('template_data')

        page_template = 'pages/payment/stripe/checkout.html'

        return render(request, page_template, {
            'environ': settings.ENVIRON,
            'prices': self.get_prices(request),
            'configuration_global': configuration(),
            'query_json': self.get_query_json(request),
            'universal_data': universal_signin_data,
            'timestamp': int(time.time()),
        })


class AjaxCheckLeadByOrder(View):
    def get(self, request):
        order_id = request.GET.get('order_id', '')
        lead_source = ''
        try:
            data = SuccessPayment.get(crm_id=order_id)
            if data is not None:
                lead_source = data.lead_source
        except Exception as e:
            logger.exception(f'Get StripeNotify {str(e)}')
            pass
        return HttpResponse(json.dumps({'lead_source': lead_source}), content_type='application/json')
