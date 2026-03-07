import hashlib
import hmac
import json
import requests
from django.conf import settings
from django.http import HttpResponse
from django.template import Template, RequestContext
from django.views import View
from elsawebsite.utils import payment_portal
from elsawebsite.utils import voucher_util
from payoo.models import MomoOrder


class CheckMomo(View):
    id_form = '<h3>Input CRM ID</h3>' \
              '<form method="GET">' \
              '<input type="text" name="crm_id">' \
              '<input type="submit" name="submit">' \
              '</form>'

    def get_momo_data(self, crm_id):
        orders = MomoOrder.get_orders(crm_id)
        partner_code = settings.MOMO_PARTNER_CODE
        access_key = settings.MOMO_ACCESS_KEY
        serect_key = settings.MOMO_SECRET_KEY
        momo_endpoint = 'https://payment.momo.vn/v2/gateway/api/query'
        data = []
        for order in orders:
            print(order.order_no)
            raw_signature = f'accessKey={access_key}&orderId={order.order_no}&partnerCode={partner_code}&requestId={order.session}'
            h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
            signature = h.hexdigest()
            body = {
                "partnerCode": str(partner_code),
                "requestId": str(order.session),
                "orderId": str(order.order_no),
                "signature": str(signature),
                "lang": "en"
            }
            response = requests.post(momo_endpoint, json=body)
            if response.status_code == 200:
                data.append([order.order_no, response.json()])
        return data

    def get(self, request):
        crm_id = request.GET.get('crm_id')
        if not crm_id:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        else:
            data = self.get_momo_data(crm_id)
            template = Template(f'<h3>CRM ID {crm_id}: Momo data</h3>'
                                f'{self.id_form}')
            return HttpResponse(template.render(RequestContext(request)))


    def post(self, request):
        try:
            tx = request.POST['transaction_id']
            item_number = request.POST['item_no']
            customer_email = request.POST['customer_email']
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
                payment_portal.PayooTweak.break_info(session)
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
                'payer_email': customer_email,
                'txn_id': tx,
                'last_name': customer_name,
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
                                            device, method, payment_info)
        # ------------------------------------------------------------------------------------
        data_lead_global = {}
        query_dict = {}
        try:
            if lead_source == 'AFF':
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
                    tracking_data = self.get_web_tracking_data(crm_id)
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

class GetOrderInfo(View):
    _model = None
    id_form = '<h3>Please make sure payment was successful then input 2c2p Order ID to re-run</h3>' \
              '<form method="GET">' \
              '<p><label for="order_id">Order ID</label>: ' \
              '<input type="text" name="order_id"></p>' \
              '<div><label for="method">Payment method</label>: ' \
              '<select name="method">' \
                '<option value="">Method...</option>' \
                '<option value="payoo">Payoo</option>' \
                '<option value="momo">Momo</option>' \
                '<option value="Shopee">Shopee</option>' \
                '<option value="th2c2p">2C2P Thailand</option>' \
                '<option value="id2c2p">2C2P Indonesia</option>' \
                '<option value="paypal_th">Paypal Thailand</option>' \
                '<option value="paypal_id">Paypal Indonesia</option>' \
                '<option value="paypal_tw">Paypal Taiwan</option>' \
                '<option value="paypal_br">Paypal Brazil</option>' \
                '<option value="paypal_jp">Paypal Japan</option>' \
                '<option value="paypal_us">Paypal US</option>' \
                '<option value="aftee_tw">Paypal Japan</option>' \
                '<option value="stripe_onetime">Stripe Onetime</option>' \
                '<option value="stripe_subscription">Stripe Subscription</option>' \
              '</select></div>' \
              '<input type="submit" name="submit">' \
              '</form>'

    def get(self, request):
        order_id = request.GET.get('order_id')
        method = request.GET.get('method')
        if not order_id or not method:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        # TODO: check order status (call 2c2p api)
        if method == "paypal_th":
            self._model = payment_portal.PaypalVietnamTweak
        elif method == "paypal_id":
            self._model = payment_portal.PaypalIndoTweak
        elif method == "paypal_tw":
            self._model = payment_portal.PaypalTaiwanTweak
        elif method == "paypal_br":
            self._model = payment_portal.PaypalBrazilTweak
        elif method == "paypal_jp":
            self._model = payment_portal.PaypalJapanTweak
        elif method == "paypal_us":
            self._model = payment_portal.PaypalUSTweak
        elif method == "aftee_tw":
            self._model = payment_portal.AfteeTaiwanTweak
        elif method == "momo":
            self._model = payment_portal.MomoTweak
        elif method == "payoo":
            self._model = payment_portal.PayooTweak
        elif method == "shopee":
            self._model = payment_portal.ShopeeTweak
        elif method == "th2c2p":
            self._model = payment_portal.My2C2PVietnamTweak
        elif method == "id2c2p":
            self._model = payment_portal.My2C2PIndoTweak
        elif method == "stripe_onetime":
            self._model = payment_portal.StripeOnetimeTweak
        elif method == "stripe_subscription":
            self._model = payment_portal.StripeSubTweak
        order_data = self._model.get_data(order_id)
        return HttpResponse(json.dumps(order_data), content_type="application/json")