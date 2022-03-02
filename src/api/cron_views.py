import time as tm
import gspread
from django.conf import settings
from api.models import Gsheet, PaypalPayment, MojoPayment, AffiliateTracking
from discount.models import UniqueDiscountCode, GotitDiscountCode
from elsawebsite.discount_plan import DiscountSecond
from elsawebsite.payment_views import PayPal, MojoReturn
from elsawebsite.utils.affiliate_tracking import AffiliateRerun

from elsawebsite.utils.gsheet import GsheetWriter

from elsawebsite.utils import email, s3, voucher_util, payment_portal

import json
import logging
from django.utils import timezone

from django.contrib.sessions.models import Session
from django.http import HttpResponse
from django.views import View

logger = logging.getLogger(__name__)

PAYPAL_METHOD = settings.PAYPAL_METHOD


class DownloadFileRatio(View):
    def get(self, request):
        try:
            s3.update_data()
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'download': 'successfully',
        }), content_type='application/json', status=200)


class GheetCron(View):
    # For gsheet error
    def get(self, request):
        logger.info('Start gsheet cronjob: re-run gsheet writing fail cases')
        rows = Gsheet.get_fail_cases()
        if len(rows) > 100:
            email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun', f'number cases: {len(rows)}')
        for row in rows[:20]:
            row.flag = True
            row.save()
            if row.function == 'special_sheets':
                if row.reason \
                        == "{'code': 403, 'message': 'The caller does not have permission', 'status': 'PERMISSION_DENIED'}" \
                        or row.reason \
                        == "{'code': 400, 'message': 'Invalid requests[0].insertDimension: You are trying to edit a protected ce":
                    # a lot of members create influencer page but did not share the rev sheet
                    # email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun',
                    #                 f'ifluencer sheet PERMISSION_DENIED, table gsheet id: {row.id}')
                    continue
            try:
                tm.sleep(1)
                func = getattr(GsheetWriter, row.function)
                func(*json.loads(row.args), **json.loads(row.kwargs))
            # except gspread.exceptions.APIError as e:
            #     logger.exception('Gsheet Cronjob')
            #     email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun', f'gspread.exceptions.APIError: {e}')
            #     return HttpResponse(json.dumps({
            #         'error': str(e),
            #     }), content_type='application/json', status=200)
            except Exception as ee:
                # should only db error since all gsheet function is silent by decorator with exception handler
                email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun', f'table gsheet id: {row.id} exceptions: {ee}')
                logger.exception('Gsheet Cronjob')
                pass
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class AffiliateRerunFailCase(View):
    # Need to Fix database issue/code before call API -> do not run as cron jib but manuall job
    def get(self, request):
        rows = AffiliateTracking.get_fail_cases()
        if len(rows) > 100:
            email.send_mail(settings.ADMIN_MAILS, 'AffiliateRerun', f'number cases: {len(rows)}')
        for row in rows[:20]:
            row.flag = True
            row.save()
            try:
                tm.sleep(1)
                func = getattr(AffiliateRerun, row.function)
                func(*json.loads(row.args), **json.loads(row.kwargs))
            except Exception as ee:
                # should only db error since all gsheet function is silent by decorator with exception handler
                email.send_mail(settings.ADMIN_MAILS, 'AffiliateRerun', f'table Affiliate id: {row.id} exceptions: {ee}')
                logger.exception('AffiliateRerun')
                pass
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsingCron(View):
    def get(self, request):
        UniqueDiscountCode.clean_using_ten_mins()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsingGotitVoucherCron(View):
    def get(self, request):
        GotitDiscountCode.clean_using_ten_mins()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsedGotitVoucherCron(View):
    def get(self, request):
        GotitDiscountCode.clean_used()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsingCronCOD(View):
    def get(self, request):
        UniqueDiscountCode.clean_using_three_days()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class CleanCron(View):
    def get(self, request):
        logger.info('Start cronjob: clearsessions')
        _ = Session.objects.filter(expire_date__lt=timezone.now()).delete()
        logger.info(f'Finish cronjob: clearsessions {_}')
        return HttpResponse(json.dumps(_), content_type='application/json', status=200)


class MojoCron(MojoReturn):
    def get(self, request):
        logger.info('Start mojo cronjob')
        rows = MojoPayment.get_cases()
        if len(rows) < 1:
            return HttpResponse(json.dumps({
                'job': 'finish',
            }), content_type='application/json', status=200)
        for row in rows:
            row.handled = True
            row.save()
            try:
                self.handle(row)
            except Exception as e:
                logger.exception('Paypal Cronjob')
                raise ValueError(f'Paypal Cronjob {row.transaction_id}: {e}')

        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)

    def handle(self, row):
        payment_request_id = row.transaction_id
        try:
            voucher = voucher_util.get_voucher_list(payment_request_id)
            if voucher:
                row.voucher = ','.join(voucher)
                row.save()
                return HttpResponse('[done]')
        except:
            pass
        payment_info = row.data.get('payment_info')
        if payment_info and payment_info.get('success'):
            if payment_info.get('payment_request', {}).get('status') != 'Completed':
                payment_info = payment_portal.get_mojo_payment(payment_request_id)
        voucher_list = self.handle_voucher(payment_request_id, payment_info)
        if voucher_list:
            row.voucher = ','.join(voucher_list)
            row.save()
        return HttpResponse('[done]')


class PaypalCron(PayPal):
    def get(self, request):
        logger.info('Start paypal cronjob')
        rows = PaypalPayment.get_cases()
        if len(rows) < 1:
            return HttpResponse(json.dumps({
                'job': 'finish',
            }), content_type='application/json', status=200)
        for row in rows:
            row.handled = True
            row.save()
            try:
                self.handle(row)
            except Exception as e:
                logger.exception('Paypal Cronjob')
                raise ValueError(f'Paypal Cronjob {row.transaction_id}: {e}')

        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)

    def handle(self, row):
        tx = row.transaction_id
        try:
            voucher = voucher_util.get_voucher_list(tx)
            if voucher:
                row.voucher = ','.join(voucher)
                row.save()
                return HttpResponse('[done]')
        except:
            pass
        paypal_data = row.data.get('data')

        amt = float(paypal_data['mc_gross'])
        item_number = paypal_data.get('item_number')
        currency = paypal_data['mc_currency'].lower()
        first_name = paypal_data['first_name']
        last_name = paypal_data['last_name']
        customer_name = (first_name + ' ' + last_name).replace('+', ' ')
        customer_email = paypal_data['payer_email'].replace('%40', '@')
        customer_country = paypal_data['residence_country']
        quantity = paypal_data.get('quantity', 1)
        device = ''
        # ------------------------------------------------------------------------------------
        order_no = item_number.split('-ELSASPEAK-')[-1]
        if order_no:
            crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
            try:
                _membership, phone, _email, discount_code, price_reducing_code, _type, name, _amt, _currency, lead_source = \
                    payment_portal.PayooTweak.break_info(session)
                amt = float(amt)
            except:
                raise
            discount_code = discount_code.split(',')[0]
            # Using data from paypal since user can swap sessions
            membership = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
            if price_reducing_code:
                usd_amount = self.convert_to_usd(amt, currency)
                prefix = discount_code
                discount_second = DiscountSecond(price_reducing_code, used=True, membership=membership,
                                                 method='paypal', price=usd_amount, prefix=prefix, lead_source=lead_source)
                if not discount_second.check_price(amt, discount_code, currency, membership):
                    row.issue = 'incorrect second discount'
                    row.save()
                    return HttpResponse('[done]')
            else:
                if _membership != membership or float(_amt) != float(amt) or _currency != currency:
                    if not self.check_price(discount_code, currency, amt, membership):
                        row.issue = 'incorrect first discount'
                        row.save()
                        return HttpResponse('[done]')
        else:
            crm_id = ''
            phone = ''
            _type = ''
            lead_source = ''
            discount_code = item_number
            price_reducing_code = ''
            membership, currency = self.get_membership_currency(amt, discount_code)
        payment_info = {
            'data': paypal_data
        }
        # ------------------------------------------------------------------------------------
        voucher_list = self.success_payment(tx, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership, quantity,
                                            amt, currency,
                                            device, settings.PAYPAL_METHOD, payment_info)

        row.voucher = ','.join(voucher_list)
        row.save()
        return HttpResponse('[done]')