
import logging
import requests
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.template import Template, RequestContext

from api.models import TrackingLeadSource

from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from elsawebsite.payment.paypal_payment import NewPayPal
from elsawebsite.utils import voucher_util, payment_portal
from zohoelsa.models import LeadsGlobal
from elsawebsite.payment.vietnam_payment import My2C2PNotifyID, My2C2PNotify, AfteeTaiwanReturn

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


class RerunAfteeTaiwan(AfteeTaiwanReturn):
    def post(self, request):
        order_id = request.POST.get('order_id')
        amount = request.POST.get('amount')
        email = request.POST.get('email')
        if not order_id or not amount:
            return HttpResponse('Order ID and amount could not be empty.')
        # TODO: check order status (call 2c2p api)
        amount = float(amount)
        try:
            result = self.handle(request, order_id, amount, email)
            return HttpResponse(content=result)
        except Exception as e:
            logger.error(e)
            return HttpResponse(content=str(e), status=500)

    def handle(self, request, order_id, amount, email):
        data_post = {
            'shop_transaction_no': order_id,
            'authorization_result': 1,
            'authorization_result_ng_reason': None,
            'customer': {
                'email': email
            },
            'amount': amount
        }
        result = self.process_payment_success(request, data_post, is_rerun=True)
        return result

class Rerun2c2pIndo(My2C2PNotifyID):
    def post(self, request):
        order_id = request.POST.get('order_id')
        amount = request.POST.get('amount')
        currency = request.POST.get('currency')
        if not order_id or not amount:
            return HttpResponse('Order ID and amount could not be empty.')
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
        result = self.process(request, data_post, is_rerun=True)
        return HttpResponse(result.content)

class Rerun2C2PThailand(My2C2PNotify):
    def post(self, request):
        order_id = request.POST.get('order_id')
        amount = request.POST.get('amount')
        currency = request.POST.get('currency')
        if not order_id or not amount:
            return HttpResponse('Order ID and amount could not be empty.')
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
        result = self.process(request, data_post, is_rerun=True)
        return HttpResponse(result.content)
