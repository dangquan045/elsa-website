import json
import logging
import requests
from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.template import Template, RequestContext
from django.views import View

from api.models import TrackingLeadSource, PaymentFailCases
from api.views_payment_integration import BotCakeMomo
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from elsawebsite.payment.paypal_payment import NewPayPal
from elsawebsite.payment.vietnam_payment import MomoFix, My2C2PNotifyID
from elsawebsite.utils import fpt, voucher_util, payment_portal, zoho
from elsawebsite.utils.payment_check import check_momo_order
from payoo.models import MomoOrder
from zohoelsa.models import LeadsGlobal
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from datetime import timedelta, datetime, time

PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class CheckPaypal(NewPayPal):
    id_form = '<h3>Input New Paypal Transaction ID</h3>' \
              '<form method="GET">' \
              '<input type="text" name="transaction_id">' \
              '<input type="submit" name="submit">' \
              '</form>'
    post_form = '' \
                '<form method="POST" style="border: solid; padding: 15px; width: 45vw; float: left;">' \
                '<input hidden type="text" name="transaction_id" value="{transaction_id}">' \
                '<p>Item No (example: INFID-ELSASPEAK-PAYPAL_NONZOHO-28ecf...bbb_paypal_b6ef)</p>' \
                '<input type="text" name="item_no" value="{item_number}">' \
                '<p>Customer email:</p>' \
                '<input type="text" name="customer_email">' \
                '<br><input type="submit" name="submit">' \
                '<p>Optional:</p>' \
                '<p>Customer name</p>' \
                '<input type="text" name="customer_name">' \
                '<p>Customer country (example: VN/ID/TH)</p>' \
                '<input type="text" name="customer_country">' \
                '</form>' \
                '<img src="https://elsaspeak.com/wp-content/uploads/2021/03/paypal_example.png"  style="width: 45vw; float: right;">'

    def get_paypal_data(self, tx):
        url = settings.PAYPAL_URL
        identity_token = settings.PAYPAL_IDENTITY_TOKEN
        body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
        paypal_response = requests.post(url, body)

        fields = paypal_response.text.split('\n')
        transaction_status = fields[0]
        if transaction_status == 'SUCCESS':
            transaction_fields = dict()
            for field in fields[1:(len(fields) - 1)]:
                details = field.split('=')
                transaction_fields[details[0]] = details[1]
            return transaction_fields
        return {}

    def get(self, request):
        transaction_id = request.GET.get('transaction_id')
        if not transaction_id:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        else:
            tx = transaction_id
            try:
                voucher = voucher_util.get_voucher_list(tx)
                if voucher:
                    template = Template(f'<h3>{tx}: Voucher Generated: {voucher}</h3>'
                                        f'{self.id_form}')
                    return HttpResponse(template.render(RequestContext(request)))
            except:
                pass

            try:
                paypal_data = self.get_paypal_data(tx)
                api = 'https://elsaspeak.com/payment/paypal1'
                cc = paypal_data.get('mc_currency')
                amt = paypal_data["mc_gross"]
                item_name = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
                item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
                if not item_name:
                    template = Template(f'{self.id_form}'
                                        f'<hr>'
                                        f'<h3 style="color: red;">{tx}: Sorry, we can not find the package for this transaction</h3>'
                                        f'<p><b>If her payment was successful</b> please input more information to rerun the case:</p>'
                                        f'{self.post_form.format(transaction_id=tx, item_number=item_number)}'
                                        )
                    return HttpResponse(template.render(RequestContext(request)))
                if paypal_data.get("custom"):
                    link = f'{api}?amt={amt}&cc={cc}&cm={paypal_data["custom"]}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
                else:
                    link = f'{api}?amt={amt}&cc={cc}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
                return redirect(link)
            except Exception as e:
                logger.exception('Retrieve paypal data ')
                template = Template(f'{self.id_form}'
                                    f'<hr>'
                                    f'<h3 style="color: red;">{tx}: Sorry, we can not find the data for this transaction</h3>'
                                    f'<p><b>If her payment was successful</b> please input more information to rerun the case:</p>'
                                    f'{self.post_form.format(transaction_id=tx, item_number="")}'
                                    )
                return HttpResponse(template.render(RequestContext(request)))

    def post(self, request):
        try:
            tx = request.POST['transaction_id']
            item_number = request.POST['item_no']
            customer_email = request.POST.get('customer_email', '')
            customer_language = request.POST.get('customer_language', '')
        except KeyError as e:
            return HttpResponse(f'Missing {e}', status=400)
        # Option field
        customer_name = request.POST.get('name', '')
        customer_country = request.POST.get('customer_country', '').upper()
        page_template = self.get_template(customer_country)
        quantity = 1
        device = ''
        # ------------------------------------------------------------------------------------
        order_no = item_number.split('-ELSASPEAK-')[-1]
        crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
        try:
            membership, phone, _email, discount_code, price_reducing_code, _type, name, amt, currency, lead_source = \
                payment_portal.PayPalTweak.break_info(session)
            amt = float(amt)
        except:
            reason = 'Wrong Item No (example: INFID-ELSASPEAK-PAYPAL_NONZOHO-28ecf710-c914-4985-8649-ac9a047a0bbb_paypal_b6ef)'
            return self.fail_case(request, reason)
        discount_code = discount_code.split(',')[0]
        if price_reducing_code:
            # usd_amount = self.convert_to_usd(amt, currency)
            # prefix = discount_code
            discount_second = DiscountSecond(price_reducing_code)
            if not discount_second.check_price(amt, discount_code, currency, membership):
                reason = 'Price is not correct'
                return self.fail_case(request, reason)
        # ------------------------------------------------------------------------------------
        payment_info = {
            'data': {
                'mc_gross': amt,
                'payment_status': 'Completed',
                'quantity': quantity,
                'payer_email': customer_email or _email,
                'txn_id': tx,
                'last_name': customer_name or name,
                'item_name': membership,
                'discount': '0.00',
                'mc_currency': currency,
                'item_number': item_number,
                'residence_country': customer_country,
                'payment_gross': amt,
            }
        }
        method = PAYPAL_METHOD
        voucher_list = self.success_payment(tx, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership, quantity,
                                            amt, currency,
                                            device, method, payment_info, language=customer_language)

        # auto redeem
        # Now paypal use for global payment of lifetime membership only.
        # User login/signup before purchasing -> auto redeem
        is_auto_redeem = self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
        if is_auto_redeem and customer_country == 'VN':
            # page_template = 'vn/subscribes/thankyou.html'
            page_template = 'pages/payment/subscribe_vn.html'

        self.send_email(customer_name, customer_email, voucher_list, discount_code, customer_country,
                        is_auto_redeem=is_auto_redeem)

        # ------------------------------------------------------------------------------------
        # Get utm_medium from LeadsGlobal
        data_lead_global = {}
        query_dict = {}
        try:
            if lead_source == 'AFF' or lead_source == 'AFFSHAREASALE':
                try:
                    discount_price, list_price = DiscountFirst(discount_code, currency).get_price_info(amt, membership)
                except:
                    discount_price, list_price = 0, 0
                self.update_lead_global(membership, crm_id, tx, payment_info['data'], discount_price, list_price,
                                        price_reducing_code, voucher_list)

                # filter data lead from crm_id
                try:
                    lead_by_crm = LeadsGlobal.objects.filter(crm_id=crm_id).get()
                    if lead_by_crm and lead_by_crm.data:
                        data_lead_global = lead_by_crm.data
                except Exception as e:
                    logger.warning(f"get LeadsGlobal by crm is not found {str(e)}")
                    pass
            else:
                try:
                    tracking_data = TrackingLeadSource.get_tracking_data(crm_id)
                    logger.info(f'query_dict {tracking_data} {crm_id}')
                    if tracking_data and tracking_data.get('query_dict'):
                        query_dict = tracking_data.get('query_dict')
                except Exception as e:
                    logger.warning(f"get get_web_tracking_data {str(e)}")
                    pass
        except:
            logger.exception('Check global')
        # ------------------------------------------------------------------------------------
        return render(request, page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': name, 'discount_code': discount_code,
                       'method': 'paypal',
                       'lead_source': lead_source, 'transaction_id': tx, 'amount': amt, 'currency': currency.upper(),
                       'data_lead_global': data_lead_global, 'query_dict': query_dict})

    def fail_case(self, request, reason):
        tx = request.POST['transaction_id']
        template = Template(f'{self.id_form}'
                            f'<hr>'
                            f'<p>{reason}</p>'
                            f'{self.post_form.format(transaction_id=tx)}'
                            )
        return HttpResponse(template.render(RequestContext(request)))


class CheckMomo(View):
    template_path = 'vn/internal/momo_payment_checking.html'

    def get_momo_data(self, crm_id):
        orders = MomoOrder.get_orders(crm_id)
        data = []
        success_case = None
        success = False
        for order in orders:
            _ = check_momo_order(order.order_no, order.session)
            if _:
                data.append(_)
                if _[1].get('resultCode') == 0 and not success:
                    success = True
                    success_case = _
        return data, success_case

    def get_voucher_data(self, order_id):
        voucher = voucher_util.get_voucher_list(order_id)
        return voucher

    def get(self, request):
        order_id = request.GET.get('order_id')
        crm_id = request.GET.get('crm_id')
        if order_id:
            data = check_momo_order(order_id)
            if data and data[1].get('resultCode') == 0:
                success = True
                order_id = data[0]
                try:
                    vouchers = self.get_voucher_data(order_id)
                    if vouchers:
                        return render(request, self.template_path, {
                            'data': data,
                            'voucher': vouchers,
                            'success': True,
                            'message': 'This is a successful payment. Vouchers were generated, no need to re-run',
                        })
                except:
                    pass
                return render(request, self.template_path, {
                    'data': data,
                    'success_order_id': order_id,
                    'success': success,
                    'message': 'The user paid successfully'
                })
            else:
                return render(request, self.template_path, {
                    'data': data,
                    'success': False,
                    'message': 'The payment was not successful'
                })
        else:
            if not crm_id:
                return render(request, self.template_path, {})
            else:
                data, success_case = self.get_momo_data(crm_id)
                if not success_case:
                    return render(request, self.template_path, {
                        'data': data,
                        'success': False,
                        'message': 'There is not any payment that was successful'
                    })
                else:
                    order_id = success_case[0]
                    try:
                        vouchers = self.get_voucher_data(order_id)
                        if vouchers:
                            return render(request, self.template_path, {
                                'data': data,
                                'voucher': vouchers,
                                'success': True,
                                'message': 'There is 1 successful payment and vouchers were generated'
                            })
                    except:
                        pass
                return render(request, self.template_path, {
                    'data': data,
                    'success_order_id': order_id,
                    'success': True,
                    'message': 'There is 1 successful payment and vouchers were not generated'
                })

    def post(self, request):
        order_id = request.POST.get('order_id')
        return self.rerun(request, order_id)

    def rerun(self, request, order_id):
        return MomoFix().base_momo_request_id(request, order_id)


class RerunBotcakeMomo(View):
    id_form = '<h3>Input Momo Order ID to check</h3>' \
              '<form method="GET">' \
              '<label for="order_id">Order ID</label>' \
              '<input type="text" name="order_id"><br>' \
              '<h2>Fill in lead id OR deal id if you want to process the case<br>' \
              '<label for="lead_id">LEAD ID</label>' \
              '<input type="text" name="lead_id"><br>' \
              '<label for="deal_id">DEAL ID</label>' \
              '<input type="text" name="deal_id"><br>' \
              '<input type="submit" name="submit">' \
              '</form>'

    def get(self, request):
        order_id = request.GET.get('order_id')
        deal_id = request.GET.get('deal_id')
        lead_id = request.GET.get('lead_id')
        if order_id and not deal_id and not lead_id:
            check = check_momo_order(order_id)
            _ = f'Result: <br>' \
                f'<pre><code>{check}</code></pre>'\
                f'NOTE: If it is ok, you can input CRM ID to rerun the case<br>' \
                '----------------------------------------------------------<br>'
            template = Template(f'{_}{self.id_form}')
            return HttpResponse(template.render(RequestContext(request)))
        if not order_id:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        return self.handle(request, order_id, deal_id, lead_id)

    def handle(self, request, order_id,  deal_id, lead_id):
        check = check_momo_order(order_id)
        if not check or check[1]['resultCode'] != 0:
            _ = "WARNING: Payment failed!<br>" \
                "------------------------<br>"
            template = Template(f'{_}{self.id_form}')
            return HttpResponse(template.render(RequestContext(request)))
        if settings.MOMO_PARTNER_CODE and check[1]['partnerCode'] != settings.MOMO_PARTNER_CODE:
            _ = "WARNING: Receiver is not ELSA!<br>" \
                "------------------------------<br>"
            template = Template(f'{_}{self.id_form}')
            return HttpResponse(template.render(RequestContext(request)))
        if lead_id:
            lead_info = zoho.get_lead_by_lead_id(lead_id)
            if lead_info:
                try:
                    json_data = json.loads(lead_info)["data"][0]
                    _ = {
                        'name': json_data['Full_Name'],
                        'phone': json_data['Phone'],
                        'email': json_data.get('Email'),
                        'crm_id': lead_id,
                        'crm_type': 'LEAD',
                        'order_id': order_id,
                        'amount': check[1]['amount'],
                        'discount_code': json_data.get('Discount_Code_Selling_Price', 'VNBOT'),
                        'price_reducing_code': '',
                        'lead_source': json_data['Lead_Source'] or 'BOTCAKE',
                        'membership': zoho.get_membership_info(json_data),
                    }
                    if not _['membership']:
                        _ = f"Do not know which package that user bought. Please check CRM"
                        template = Template(f'{_}{self.id_form}')
                        return HttpResponse(template.render(RequestContext(request)))
                    voucher_list = BotCakeMomo().handle(_)
                    _ = f"RESULT: Voucher {voucher_list} was sent to user!<br>" \
                        "------------------------------<br>"
                    template = Template(f'{_}{self.id_form}')
                    return HttpResponse(template.render(RequestContext(request)))
                except Exception as e:
                    _ = f"ERROR: {e}!<br>" \
                        "------------------------------<br>"
                    template = Template(f'{_}{self.id_form}')
                    return HttpResponse(template.render(RequestContext(request)))
            else:
                _ = f"WARNING: Can not find lead {lead_id} from CRM!<br>" \
                    "------------------------------<br>"
                template = Template(f'{_}{self.id_form}')
                return HttpResponse(template.render(RequestContext(request)))
        if deal_id:
            deal_info = zoho.get_deal_from_deal_zoho(deal_id)
            if deal_info:
                logger.info(f'User payment by Deal, deal info: {deal_info}')
                name, email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
                if stage.lower() == 'closed won' or deal_info.get('Code'):
                    _ = f"WARNING: DEAL was closed already!<br>" \
                        "------------------------------<br>"
                    template = Template(f'{_}{self.id_form}')
                    return HttpResponse(template.render(RequestContext(request)))

                _ = {
                    'name': name,
                    'phone': phone,
                    'email': email,
                    'crm_id': deal_id,
                    'crm_type': 'DEAL',
                    'order_id': order_id,
                    'amount': check[1]['amount'],
                    'discount_code': deal_info.get('Discount_Code_Selling_Price', 'TELVI'),
                    'price_reducing_code': '',
                    'lead_source': deal_info['Lead_Source'] or 'BOTCAKE',
                    'membership': membership,
                }
                voucher_list = BotCakeMomo().handle(_)
                _ = f"RESULT: Voucher {voucher_list} was sent to the user!<br>" \
                    "----------------------------------------<br>"
                template = Template(f'{_}{self.id_form}')
                return HttpResponse(template.render(RequestContext(request)))
            else:
                _ = f"WARNING: Can not find deal {deal_id} from CRM!<br>" \
                    "------------------------------<br>"
                template = Template(f'{_}{self.id_form}')
                return HttpResponse(template.render(RequestContext(request)))


class Rerun2c2pIndo(My2C2PNotifyID):
    id_form = '<h3>Please make sure payment was successful then input 2c2p Order ID to re-run</h3>' \
              '<form method="GET">' \
              '<label for="order_id">Order ID</label><br>' \
              '<input type="text" name="order_id"><br>' \
              '<label for="amount">Amount</label><br>' \
              '<input type="number" name="amount"><br>' \
              '<label for="currency">Currency</label><br>' \
              '<input type="text" name="currency" value="IDR"><br><br>' \
              '<input type="submit" name="submit">' \
              '</form>'

    def get(self, request):
        order_id = request.GET.get('order_id')
        amount = request.GET.get('amount')
        currency = request.GET.get('currency')
        if not order_id or not amount:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        # TODO: check order status (call 2c2p api)
        amount = float(amount)
        return self.handle(request, order_id, amount, currency)

    def handle(self, request, order_id, amount, currency):
        data_post = {
            self._order_no_key: order_id,
            self._status_key: self._expected_status[0],
            self._merchant_key: self._merchant,
            self._currency_key: currency,
            self._amount_key: amount
        }
        result = self.process(request, data_post)
        _ = f"{result.content}" \
            "------------------------------<br>"
        template = Template(f'{_}{self.id_form}')
        return HttpResponse(template.render(RequestContext(request)))


class VNPaymentFailCases(View):
    _models = PaymentFailCases
    _template = 'vn/payment_fail_cases.html'
    title = 'Payment fail cases management'
    description = 'Payment fail cases'

    def query(self):
        return self._models.objects.filter(flag=False)

    def process_paginator(self, rows, page, page_size):
        paginator = Paginator(rows, page_size)

        try:
            data = paginator.page(page)
        except PageNotAnInteger:
            data = paginator.page(1)
        except EmptyPage:
            data = paginator.page(paginator.num_pages)

        return data

    def get_rows(self, request):
        today = datetime.now()
        previous = today - timedelta(5)

        from_date = request.GET.get('from_date', None)
        to_date = request.GET.get('to_date', None)
        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
                to_date = to_date + timedelta(days=1)
            else:
                to_date = datetime.strftime(today, '%Y-%m-%d %H:%M:%S')
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        rows = self.query().filter(
            created__gte=from_date,
            created__lte=to_date
        ).order_by('-created')
        if len(rows) == 0:
            return []
        return rows

    def get(self, request):
        context = {
            'title': self.title,
            'description': self.description,
        }
        rows = self.get_rows(request)
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 15)
        data = self.process_paginator(rows, page, page_size)
        context['rows'] = data
        return render(request, self._template, context)
    
    def post(self, request):
        context = {
            'title': self.title,
            'description': self.description,
        }
        query = request.POST.get('query', '')
        rows = self.query()
        rows = rows.filter(email=query)
        context['rows'] = self.process_paginator(rows, 1, 15)
        return render(request, self._template, context)
