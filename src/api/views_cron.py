import json
import logging
import time as tm
import traceback
from datetime import datetime, timedelta
import os
import requests
from django.conf import settings
from django.contrib.sessions.models import Session
from django.http import HttpResponse
from django.utils import timezone
from django.views import View
from django.db import connection, transaction

from api.models import Gsheet, PaypalPayment, MojoPayment, ZohoFailedConversion
from api.models_yola import YolaActivationCode
from configuration.data import configuration, CONFIGURATION_DEV
from discount.models import UniqueDiscountCode, GotitDiscountCode
from elsawebsite.discount_plan import DiscountSecond
from elsawebsite.payment.local_payment import MojoReturn
from elsawebsite.payment.paypal_payment import PayPal
from elsawebsite.utils import email, s3, voucher_util, payment_portal, zoho
from elsawebsite.utils.gsheet import GsheetWriter
from helper import profile as pf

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


# @pf.run_async_in_thread
def rerun_gsheet_row(row):
    try:
        func = getattr(GsheetWriter, row.function)
        _kwargs = json.loads(row.kwargs)
        _kwargs['rerun'] = True
        func(*json.loads(row.args), **_kwargs)
    except Exception as ee:
        logger.exception(f'Gsheet Cronjob: table gsheet id: {row.id}')


class GheetCronDebug(View):
    # For gsheet error
    def get(self, request):
        _id = request.GET.get('id')
        _email = request.GET.get('email')
        if _id:
            rows = Gsheet.get_by_id(_id)
        elif _email:
            rows = Gsheet.get_by_email(_email)
        else:
            rows = Gsheet.get_fail_cases()

        row_ids = []
        for row in rows[:2]:
            row_ids.append(row.id)
            row.flag = True
            row.save()
            if row.function == 'special_sheets':
                if row.reason == \
                        "{'code': 403, 'message': 'The caller does not have permission', 'status': 'PERMISSION_DENIED'}" \
                        or row.reason \
                        == "{'code': 400, 'message': 'Invalid requests[0].insertDimension: You are trying to edit a protected ce"\
                        or row.reason == "{'code': 404, 'message': 'Requested entity was not found.', 'status': 'NOT_FOUND'}"\
                        or row.reason.startswith("{'code': 400, 'message': 'Invalid JSON payload received."):
                    # a lot of members create influencer page but did not share the rev sheet
                    # email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun',
                    #                 f'ifluencer sheet PERMISSION_DENIED, table gsheet id: {row.id}')
                    continue
            tm.sleep(2)
            rerun_gsheet_row(row)
        return HttpResponse(json.dumps({
            'job': 'finish',
            'rows': row_ids
        }), content_type='application/json', status=200)


class GheetCron(View):
    # For gsheet error
    def get(self, request):
        if configuration(key=CONFIGURATION_DEV).get('stop_gsheet_cron', '') == 'stop':
            return HttpResponse(json.dumps({
                'job': 'finish',
            }), content_type='application/json', status=200)
        logger.info('Start gsheet cronjob: re-run gsheet writing fail cases')
        rows = Gsheet.get_fail_cases()
        # if len(rows) > 100:
        #     email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun', f'number cases: {len(rows)}', bcc_to_admins=False)
        row_ids = []
        for row in rows[:10]:
            row_ids.append(row.id)
            row.flag = True
            row.save()
            if row.function == 'special_sheets':
                if row.reason \
                        == "{'code': 403, 'message': 'The caller does not have permission', 'status': 'PERMISSION_DENIED'}" \
                        or row.reason \
                        == "{'code': 400, 'message': 'Invalid requests[0].insertDimension: You are trying to edit a protected ce" \
                        or row.reason == "{'code': 404, 'message': 'Requested entity was not found.', 'status': 'NOT_FOUND'}" \
                        or row.reason.startswith("{'code': 400, 'message': 'Invalid JSON payload received."):
                    # a lot of members create influencer page but did not share the rev sheet
                    # email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun',
                    #                 f'ifluencer sheet PERMISSION_DENIED, table gsheet id: {row.id}')
                    continue
            tm.sleep(2)
            rerun_gsheet_row(row)
        return HttpResponse(json.dumps({
            'job': 'finish',
            'rows': row_ids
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
    def drop_inactive_replica(self):
        with connection.cursor() as cursor:
            cursor.execute('select pg_drop_replication_slot(slot_name) from pg_replication_slots where active = false;')
            row = cursor.fetchall()
        return row

    def get(self, request):
        logger.info('Start cronjob: clearsessions')
        _ = Session.objects.filter(expire_date__lt=timezone.now()).delete()
        try:
            if configuration(key=CONFIGURATION_DEV).get('drop_inactive_replica', '') == 'true':
                self.drop_inactive_replica()
        except:
            # TODO: monitor
            logger.exception(f'Cronjob: drop_inactive_replica')
        # logger.info(f'Finish cronjob: clearsessions {_}')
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
        if row.voucher:
            return HttpResponse('[done]')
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
        if row.voucher:
            return HttpResponse('[done]')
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
            crm_id = payment_portal.PayPalTweak.get_crm_id(order_no)
            all_data = self._tweak.get_all_data(order_no)
            payment_info, extra = all_data['order_info'], all_data['extra']
            language = extra.get('language')
            # crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
            try:
                _membership, phone, _email, discount_code, price_reducing_code, _type, name, _amt, _currency, lead_source = \
                    payment_info
                amt = float(amt)
            except:
                raise
            discount_code = discount_code.split(',')[0]
            # Using data from paypal since user can swap sessions
            membership = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
            if price_reducing_code:
                # usd_amount = self.convert_to_usd(amt, currency)
                # prefix = discount_code
                discount_second = DiscountSecond(price_reducing_code)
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
            language = ''
        payment_info = {
            'data': paypal_data
        }

        # ------------------------------------------------------------------------------------
        try:
            voucher_list = self.success_payment(tx, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                            lead_source, discount_code, price_reducing_code, membership, quantity,
                                            amt, currency,
                                            device, settings.PAYPAL_METHOD, payment_info, language=language)
        except Exception as e:
            logger.error(f"cron/paypal: could not handle success payment: {str(e)}")
            voucher_list = []
            pass

        row.voucher = ','.join(voucher_list)
        try:
            row.save()
        except:
            logger.exception('save paypal voucher')

        try:
            is_auto_redeem = self.auto_redeem(crm_id, self.voucher_dict, order_no, membership)
            self.send_email(customer_name, customer_email, voucher_list, discount_code, customer_country,
                            is_auto_redeem=is_auto_redeem, product_types=self.get_product_types(self.package_dict))
        except Exception as e:
            logger.error(f"cron/paypal: the redeem/send email not working correctly: {str(e)}")
            pass
        return HttpResponse('[done]')


class ZohoFailedConversionCron(View):
    ALLOWED_FUNCTIONS = {
        'convert_lead_to_deal': zoho.convert_lead_to_deal,
    }

    def get(self, request):
        logger.info('Start ZohoFailedConversion cronjob')
        rows = ZohoFailedConversion.get_fail_cases()[:20]
        if len(rows) < 1:
            return HttpResponse(json.dumps({'job': 'finish no data'}), content_type='application/json', status=200)
        reprocessed = []
        for row in rows:
            try:
                function_name = row.function
                if function_name not in self.ALLOWED_FUNCTIONS:
                    row.flag = True
                    row.reason = f"Function {function_name} not allowed for rerun"
                    row.save()
                    continue
                func = self.ALLOWED_FUNCTIONS[function_name]
                args = json.loads(row.args) if row.args else []
                kwargs_auth = json.loads(row.kwargs) if row.kwargs else {}
                try:
                    func(*args, **kwargs_auth)
                    row.mark_attempt(success=True)
                except Exception as e:
                    row.mark_attempt(success=False, reason=str(e))
                    logger.exception(f'ZohoFailedConversion cronjob failed running {row.function} for id {row.id}')
                    continue
                reprocessed.append(row.id)
            except Exception as e:
                logger.exception(f'Unexpected error processing ZohoFailedConversion id {row.id}\n{e}')
                continue

        return HttpResponse(json.dumps({'job': 'finish', 'reprocessed': reprocessed}), content_type='application/json', status=200)


class ClearCRMLead(View):
    @pf.run_async_in_thread
    def handle(self):
        try:
            delete_query = """DELETE from zohoelsa_leads zl
where zl.created <= %s"""
            today = timezone.now()
            previous_week = today - timedelta(days=1)
            query_params = [previous_week.strftime('%Y-%m-%d')]
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(delete_query, query_params)
        except:
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearCRMLead', f'exception: {traceback.format_exc()}', bcc_to_admins=False)

    def get(self, request):
        self.handle()
        return HttpResponse(json.dumps({'status': 'called'}), content_type='application/json', status=200)


class ClearPaymentFailCase(View):
    @pf.run_async_in_thread
    def handle(self):
        try:
            delete_query = """DELETE FROM api_paymentfailcases fc WHERE fc.created <= %s"""
            today = timezone.now()
            previous_week = today - timedelta(days=30)
            query_params = [previous_week.strftime('%Y-%m-%d')]
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(delete_query, query_params)
                # Also clear Zoho failed conversion cases older than 15 days
                try:
                    previous_15_days = today - timedelta(days=15)
                    deleted_count, _ = ZohoFailedConversion.objects.filter(created__lte=previous_15_days).delete()
                    logger.info(f'ClearPaymentFailCase: deleted {deleted_count} ZohoFailedConversion cases older than {previous_15_days}')
                except Exception:
                    logger.exception('ClearPaymentFailCase: failed to delete ZohoFailedConversion old records')
        except:
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearPaymentFailCase', f'exception: {traceback.format_exc()}', bcc_to_admins=False)

    def get(self, request):
        self.handle()
        return HttpResponse(json.dumps({'status': 'called'}), content_type='application/json', status=200)


class YolaVoucherCron(View):
    def get(self, request):
        self.handle()
        return HttpResponse(json.dumps({'status': 'called'}), content_type='application/json', status=200)

    @pf.run_async_in_thread
    def handle(self):
        YolaActivationCode.get_remain_number()
