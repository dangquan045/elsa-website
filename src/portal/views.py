import json
import csv
from django.db.models import Q
from django.views import View
from django.shortcuts import render
from django.http import HttpResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from api.models import PaymentFailCases
from datetime import timedelta, datetime, time
from elsawebsite.utils.payment_check import check_momo_order
from elsawebsite.utils import voucher_util
from api.views_payment_integration import BotCakeMomo
from django.conf import settings
from elsawebsite.utils import zoho
from payoo.models import MomoOrder
from elsawebsite.payment.vietnam_payment import MomoFix, PaypalVietnamReturn, PaypalUSReturn, PaypalIndoReturn, PaypalHongkongReturn, PaypalTaiwanReturn, PaypalSingaporeReturn, PaypalMalaysiaReturn, PaypalPhilippinesReturn, PaypalJapanReturn
from api.models import Gsheet
from elsawebsite.utils.gsheet import GsheetReport

class PaymentPortalView(View):
    _template = 'vn/payment-portal/views/dashboard.html'
    title = 'Payment portal dashboard'

    def get(self, request):
        return render(request, self._template, {})


class VNPaymentFailCases(View):
    _models = PaymentFailCases
    _template = 'vn/payment-portal/views/payment_fail_cases.html'
    title = 'Payment fail cases management'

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
        method = request.GET.get('method', '')

        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
                to_date = to_date + timedelta(days=0)
            else:
                to_date = datetime.strftime(today, '%Y-%m-%d')
                to_date = to_date + timedelta(days=1)
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        filter_criteria = Q(created__gte=from_date) & Q(created__lte=to_date)
        if method:
            filter_criteria &= Q(method=method)

        rows = self.query().filter(filter_criteria).order_by('-created')
        if len(rows) == 0:
            return [], from_date, to_date, method
        return rows, from_date, to_date, method

    def get(self, request):
        context = {
            'title': self.title
        }
        rows, from_date, to_date, method = self.get_rows(request)
        page_size = request.GET.get('page_size', 15)
        page = request.GET.get('page', 1)
        data = self.process_paginator(rows, page, page_size)
        context['rows'] = data
        context['from_date'] = from_date
        context['to_date'] = to_date
        context['method'] = method
        return render(request, self._template, context)

    def post(self, request):
        query = request.POST.get('query', '')
        context = {
            'title': self.title,
            'search_term': query
        }
        rows = self.query()
        rows = rows.filter(email=query)
        context['rows'] = self.process_paginator(rows, 1, 15)
        return render(request, self._template, context)


class RerunBotcakeMomo(View):
    _template = 'vn/payment-portal/views/botcake-momo.html'
    title = 'Botcake MoMo check & re-run orders fail cases'

    def get(self, request):
        order_id = request.GET.get('order_id', '')
        deal_id = request.GET.get('deal_id', '')
        lead_id = request.GET.get('lead_id', '')
        context = {
            'title': self.title,
            'order_id': order_id,
            'lead_id': lead_id,
            'deal_id': deal_id
        }
        if order_id and not deal_id and not lead_id:
            check = check_momo_order(order_id)
            context['result'] = check[1]
            return render(request, self._template, context)
        if not order_id:
            return render(request, self._template, context)

        return self.handle(request, order_id, deal_id, lead_id)

    def handle(self, request, order_id,  deal_id, lead_id):
        context = {
            'order_id': order_id,
            'lead_id': lead_id,
            'deal_id': deal_id
        }
        check = check_momo_order(order_id)
        if not check or check[1]['resultCode'] != 0:
            context['error_message'] = 'Order is invalid. Please check again!'
            return render(request, self._template, context)
        if settings.MOMO_PARTNER_CODE and check[1]['partnerCode'] != settings.MOMO_PARTNER_CODE:
            context['error_message'] = 'Receiver is not ELSA'
            return render(request, self._template, context)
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
                        context['error_message'] = 'Do not know which package that user bought. Please check CRM'
                        return render(request, self._template, context)
                    voucher_list = BotCakeMomo().handle(_)
                    context['success_message'] = f'Voucher {voucher_list} was sent to user!'
                    return render(request, self._template, context)
                except Exception as e:
                    context['error_message'] = f"ERROR: {e}"
                    return render(request, self._template, context)
            else:
                context['error_message'] = f'Can not find lead {lead_id} from CRM!'
                return render(request, self._template, context)

        elif deal_id:
            deal_info = zoho.get_deal_from_deal_zoho(deal_id)
            if deal_info:
                try:
                    name, email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
                    if stage.lower() == 'closed won' or deal_info.get('Code'):
                        context['error_message'] = 'DEAL was closed already!'
                        return render(request, self._template, context)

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
                    context['success_message'] = f'Voucher {voucher_list} was sent to the user!'
                    return render(request, self._template, context)
                except Exception as e:
                    context['error_message'] = f"ERROR: {e}"
                    return render(request, self._template, context)
            else:
                context['error_message'] = f'Can not find deal {deal_id} from CRM!'
                return render(request, self._template, context)
        else:
            context['error_message'] = 'Please input lead id or deal id to run the process'
            return render(request, self._template, context)

class RerunPayPalLocal(View):
    _template = 'vn/payment-portal/views/rerun-paypal.html'
    title = 'Re-run PayPal fail cases'
    def get_class(self, local_name):
        _ = {
            'HK': PaypalHongkongReturn(),
            'ID': PaypalIndoReturn(),
            'JP': PaypalJapanReturn(),
            'TW': PaypalTaiwanReturn(),
            'SG': PaypalSingaporeReturn(),
            'MY': PaypalMalaysiaReturn(),
            'PH': PaypalPhilippinesReturn(),
            'TH': PaypalVietnamReturn(),
            'US': PaypalUSReturn(),
        }
        return _.get(local_name)

    def get(self, request):
        return render(request, self._template)

    def handle(self, request, local_name, order_id, amount, currency):
        data_post = {
            "status": "COMPLETED",
            "details": [],
            "purchase_units": [{
                "payments": {
                    "captures": [{
                        "id": "5RL51782N7948633S",
                        "status": "COMPLETED",
                        "amount": {
                            "currency_code": currency,
                            "value": amount
                        },
                        "invoice_id": order_id
                    }]
                }
            }]
        }
        _ = self.get_class(local_name)
        if _:
            res = _.process(request, data_post, form_data={}, is_rerun=True)
            return res

    def post(self, request):
        try:
            local_name = request.POST.get('local_name')
            order_id = request.POST.get('order_id')
            amount = request.POST.get('amount')
            currency = request.POST.get('currency')
            if not order_id or not amount or not local_name:
                return HttpResponse('Local name, Order ID and amount could not be empty.')
            response = self.handle(request, local_name, order_id, amount, currency)
            return HttpResponse(f'Re-run request was sent successfully.\{str(response)}')
        except Exception as e:
            return HttpResponse(f'Error occurred: {str(e)}')


class CheckMomo(View):
    template_path = 'vn/payment-portal/views/momo_payment_checking.html'
    title = 'Check Momo Order'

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
        order_id = request.GET.get('order_id', '')
        crm_id = request.GET.get('crm_id', '')
        context = {
            'title': self.title,
            'order_id': order_id,
            'crm_id': crm_id
        }
        if order_id:
            data = check_momo_order(order_id)
            if data and data[1].get('resultCode') == 0:
                order_id = data[0]
                try:
                    vouchers = self.get_voucher_data(order_id)
                    if vouchers:
                        context['data'] = data
                        context['success'] = False
                        context['voucher'] = vouchers
                        context['message'] = 'This is a successful payment. Vouchers were generated, no need to re-run'
                        return render(request, self.template_path, context)
                except:
                    pass
                context['data'] = data
                context['success'] = True
                context['message'] = 'The user paid successfully'
                return render(request, self.template_path, context)
            else:
                context['data'] = data
                context['success'] = False
                context['message'] = 'The payment was not successful'
                return render(request, self.template_path, context)
        else:
            if not crm_id:
                return render(request, self.template_path, {})
            else:
                data, success_case = self.get_momo_data(crm_id)
                if not success_case:
                    context['data'] = data
                    context['success'] = False
                    context['message'] = 'There is not any payment that was successful'
                    return render(request, self.template_path, context)
                else:
                    order_id = success_case[0]
                    try:
                        vouchers = self.get_voucher_data(order_id)
                        if vouchers:
                            context['data'] = data
                            context['success'] = True
                            context['voucher'] = vouchers
                            context['message'] = 'There is 1 successful payment and vouchers were generated'
                            return render(request, self.template_path, context)
                    except:
                        pass
                context['data'] = data
                context['success'] = True
                context['message'] = 'There is 1 successful payment and vouchers were not generated'
                return render(request, self.template_path, context)

    def post(self, request):
        order_id = request.POST.get('order_id')
        return self.rerun(request, order_id)

    def rerun(self, request, order_id):
        return MomoFix().base_momo_request_id(request, order_id)


class CheckPayoo(View):
    template_path = 'vn/payment-portal/views/payoo_payment_checking.html'
    title = 'Check Payoo Order'

    def get(self, request):
        order_id = request.GET.get('order_id', '')
        context = {
            'title': self.title,
            'order_id': order_id
        }
        if order_id:
            from elsawebsite.utils.payment_portal import PayooTweak
            data = PayooTweak.get_data(order_id)
            if data:
                context['data'] = data
                context['success'] = True
            return render(request, self.template_path, context)
        else:
            return render(request, self.template_path, {})

    def post(self, request):
        order_id = request.POST.get('order_id')
        return self.rerun(request, order_id)

    def rerun(self, request, order_id):
        from elsawebsite.payment.vietnam_payment import PayooFix
        return PayooFix().base_payoo_order_id(request, order_id)

class GsheetFailCases(View):
    _models = Gsheet
    _template = 'vn/payment-portal/views/gsheet_cases.html'
    title = 'Report Gsheet fail cases'
    description = 'Gsheet fail cases'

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
        today = datetime.now().date()
        previous = today - timedelta(1)

        from_date = request.GET.get('from_date', None)
        to_date = request.GET.get('to_date', None)
        function = request.GET.get('function', None)
        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
                to_date = to_date + timedelta(days=1)
            else:
                to_date = datetime.combine(today, time())
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        rows = self.query().filter(
            function=function,
            created__gte=from_date,
            created__lte=to_date
        ).order_by('created')
        # print(function, from_date, to_date, rows.query)
        if len(rows) == 0:
            return []
        processed_rows = []
        for row in rows:
            func = getattr(GsheetReport, row.function)
            processed_rows.extend(func(*json.loads(row.args), **json.loads(row.kwargs)))

        return processed_rows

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

        if query != 'export csv':
            rows = self.query()
            rows = rows.filter(email=query)
            processed_rows = []
            for row in rows:
                func = getattr(GsheetReport, row.function)
                processed_rows.extend(func(*json.loads(row.args), **json.loads(row.kwargs)))
            context['rows'] = self.process_paginator(processed_rows, 1, 15)
            return render(request, self._template, context)
        else:
            processed_rows = self.get_rows(request)
            return self._export_csv(processed_rows)

    def _export_csv(self, rows, keys=[]):
        output = []
        response = HttpResponse(content_type='text/csv')
        _time = datetime.now().strftime('%Y-%m-%d %Hh-%Mm-%Ss')
        response['Content-Disposition'] = f'attachment; filename=gsheet-{_time}.csv'
        writer = csv.writer(response)
        if keys:
            writer.writerow(keys)
        for row in rows:
            output.append(row)
        writer.writerows(output)
        return response
