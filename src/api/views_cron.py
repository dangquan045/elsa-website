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

from api.models import Gsheet, PaypalPayment, MojoPayment, AffiliateTracking, HubSpotJob, HubSpotForm, ZohoFailedConversion
from api.models_affiliate import AccessTradeCPQLModel
from api.models_yola import YolaActivationCode
from configuration.data import configuration, CONFIGURATION_DEV
from discount.models import UniqueDiscountCode, GotitDiscountCode
from elsawebsite.discount_plan import DiscountSecond
from elsawebsite.payment.local_payment import MojoReturn
from elsawebsite.payment.paypal_payment import PayPal
from elsawebsite.utils import email, s3, voucher_util, payment_portal, zoho
from elsawebsite.utils.affiliate_tracking import AffiliateRerun, AccessTradeCPQL
from elsawebsite.utils.gsheet import GsheetWriter, post_to_tracking_hubspot
from elsawebsite.utils.zoho import create_lead_handler, break_quantity_memberships
from helper import profile as pf
from influencers.models import Influencer
from third_parties.hubspot_tool.settings import HUBSPOT_API_KEY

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


class AffiliateRerunFailCase(View):
    # Need to Fix database issue/code before call API -> do not run as cron jib but manuall job
    def get(self, request):
        rows = AffiliateTracking.get_fail_cases()
        if len(rows) > 100:
            email.send_mail(settings.ADMIN_MAILS, 'AffiliateRerun', f'number cases: {len(rows)}', bcc_to_admins=False)
        for row in rows[:20]:
            row.flag = True
            row.save()
            try:
                tm.sleep(1)
                func = getattr(AffiliateRerun, row.function)
                func(*json.loads(row.args), **json.loads(row.kwargs))
            except Exception as ee:
                # should only db error since all gsheet function is silent by decorator with exception handler
                email.send_mail(settings.ADMIN_MAILS, 'AffiliateRerun', f'table Affiliate id: {row.id} exceptions: {ee}'
                                , bcc_to_admins=False)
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


class HubSpotCron(View):
    form_guid = 'cbc3b7d3-b4f9-4dde-87c3-311e6b9e7dbc'
    influencer_id = 'canhbuom-edu'
    limit = 5

    @staticmethod
    def get_url(url, limit=None, after=None):
        # print('get_url', url, limit, after)
        try:
            querystring = {"hapikey": HUBSPOT_API_KEY}
            if limit:
                querystring['limit'] = limit
            if after:
                querystring['after'] = after
            headers = {'accept': 'application/json'}
            response = requests.request("GET", url, headers=headers, params=querystring)
            # print(response.text)
            data = json.loads(response.text)
        except Exception as e:
            data = None
            logger.exception('call hubspot api exception')

        return data


class HubSpotLeadCron(HubSpotCron):
    action_flag = 1

    def get(self, request):
        logger.info('Start cronjob import lead from hubspot form')
        row = HubSpotJob.get_last_run(self.action_flag)
        after = None
        limit = self.limit
        action_args = {
            'limit': limit,
        }

        if row:
            latest_submitted_at = row.action_args['latest_submitted_at']
            if row.finished:
                last_run_time = datetime.utcfromtimestamp(latest_submitted_at / 1000)
                action_args['latest_submitted_at'] = latest_submitted_at
                current = HubSpotJob.new(action_args=action_args, action_flag=self.action_flag, action_time=last_run_time)
            else:
                last_run_time = row.action_time
                current = row
                limit = row.action_args['limit']
                if 'after' in row.action_args:
                    after = row.action_args['after']
        else:
            # first time
            latest_submitted_at = 1652769073805
            last_run_time = datetime.utcfromtimestamp(latest_submitted_at / 1000)
            current = HubSpotJob.new(action_args=action_args, action_flag=self.action_flag, action_time=last_run_time)

        try:
            url = f"https://api.hubapi.com/form-integrations/v1/submissions/forms/{self.form_guid}"
            rows = self.get_url(url, limit, after)
            if rows and 'results' in rows:
                last_run_time_ms = int(last_run_time.timestamp() * 1000)
                finished = False
                results = rows['results']

                if len(results) > 0:
                    if results[0]['submittedAt'] > latest_submitted_at:
                        latest_submitted_at = results[0]['submittedAt']

                    for data in results:
                        if data['submittedAt'] <= last_run_time_ms:
                            finished = True
                            break

                        self.handle_insert(data)
                else:
                    finished = True

                if finished:
                    action_args['latest_submitted_at'] = latest_submitted_at
                    current.action_args = action_args
                    current.finished = finished
                    current.save()
                    self.write_lead_to_sheet()
                else:
                    if 'paging' in rows:
                        action_args['latest_submitted_at'] = latest_submitted_at
                        action_args['after'] = rows['paging']['next']['after']
                        current.action_args = action_args
                        current.save()
                        tm.sleep(5)
                        self.handle_paging_next(request)
        except Exception as e:
            logger.exception('import lead from hubspot form exception')

        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)

    def handle_insert(self, row):
        _email = None
        for value in row['values']:
            if value['name'] == 'email':
                _email = value['value']
                break

        if _email:
            submitted_at = datetime.utcfromtimestamp(int(row['submittedAt']) / 1000)

            HubSpotForm.new(
                form_guid=self.form_guid,
                submitted_at=submitted_at,
                page_url=row.get('pageUrl'),
                values=row['values'],
                email=_email,
            )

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

    @pf.run_async_in_thread
    def handle_paging_next(self, request):
        HubSpotLeadCron().get(request)

    @pf.run_async_in_thread
    def write_lead_to_sheet(self):
        try:
            qs = HubSpotForm.objects.filter(is_write=False, page_url__icontains='canhbuom')
            data = qs.order_by('submitted_at')[:5]
            total = qs.count()
            # print('write hubspot lead to sheet', len(data), total)
            influencer = Influencer.objects.filter(influencer_id=self.influencer_id).first()

            finished = []
            if data and influencer:
                for row in data:
                    obj = {}
                    for value in row.data['values']:
                        obj[value['name']] = value['value']

                    post_to_tracking_hubspot(
                        gsheet_id=influencer.gsheet_id,
                        worksheet=0,
                        type_of_contact=obj.get('type_of_contact', ''),
                        firstname=obj.get('firstname', ''),
                        lastname=obj.get('lastname', ''),
                        email=obj.get('email'),
                        phone=obj.get('phone', ''),
                        company=obj.get('company', ''),
                        expected_number_of_learners=obj.get('expected_number_of_learners', ''),
                        message=obj.get('message', ''),
                        submitted_at=row.submitted_at.strftime("%Y-%m-%d"),
                    )

                    finished.append(row.id)

                if len(finished) > 0:
                    HubSpotForm.objects.filter(id__in=finished).update(is_write=True)

                if len(data) < total:
                    self.write_lead_to_sheet()

        except Exception as e:
            logger.exception('hubspot write lead to sheet get data exception')


class HubSpotDealCron(HubSpotCron):
    action_flag = 2

    def get(self, request):
        logger.info('Start cronjob import deal from hubspot form')
        row = HubSpotJob.get_last_run(self.action_flag)
        last_run_time = datetime.now()
        action_args = {
            'limit': self.limit,
            'offset': 0
        }
        try:
            if row and not row.finished:
                action_args = {
                    'limit': row.action_args['limit'],
                    'offset': row.action_args['offset']
                }
                current = row
            else:
                current = HubSpotJob.new(action_args=action_args, action_flag=self.action_flag, action_time=last_run_time)

            qs = HubSpotForm.objects.filter(is_deal=False, page_url__icontains='canhbuom').exclude(contact_id=0)
            data = qs.order_by('submitted_at')[action_args['offset']:action_args['offset'] + action_args['limit']]
            total = qs.count()
            # print('import deal from hubspot', len(data), total, action_args, action_args['offset'], action_args['offset'] + action_args['limit'])
            finished = False
            if len(data) > 0:
                self.handle_find_new_deal(data)
                action_args['offset'] = action_args['offset'] + len(data)
                if action_args['offset'] < total:
                    current.action_args = action_args
                    current.save()
                    tm.sleep(5)
                    self.handle_paging_next(request)
                else:
                    finished = True
            else:
                finished = True

            if finished:
                current.finished = True
                current.save()
        except Exception as e:
            logger.exception('import deal from hubspot form exception')

        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)

    def handle_find_new_deal(self, data):
        for row in data:
            contact_id = row.contact_id
            _email = row.email

            if not contact_id:
                url = f'https://api.hubapi.com/contacts/v1/contact/email/{_email}/profile'
                response = self.get_url(url)
                if response and 'vid' in response:
                    contact_id = response.get('vid')
                    HubSpotForm.update_contact_id(_email, contact_id)
                if response and 'message' in response and response['message'] == 'contact does not exist':
                    HubSpotForm.update_contact_id(_email, 0)

            deals = []
            if contact_id:
                url = f'https://api.hubapi.com/crm-associations/v1/associations/{contact_id}/HUBSPOT_DEFINED/4'
                response = self.get_url(url)
                if response:
                    deals = response.get('results', [])

            if len(deals) > 0:
                for deal_id in deals:
                    url = f'https://api.hubapi.com/deals/v1/deal/{deal_id}'
                    response = self.get_url(url)
                    obj = {}
                    if response:
                        properties = response['properties']
                        obj['dealname'] = properties['dealname']['value']
                        obj['hs_forecast_amount'] = properties['hs_forecast_amount']['value']
                        create_date = int(properties['createdate']['value'])
                        obj['createdate'] = datetime.utcfromtimestamp(create_date / 1000).strftime("%Y-%m-%d")
                        obj['email'] = _email
                        obj['dealstage'] = properties['dealstage']['value']
                        close_date = int(properties['closedate']['value'])
                        obj['closedate'] = datetime.datetime.utcfromtimestamp(close_date / 1000).strftime("%Y-%m-%d")
                        self.write_deal_to_sheet(obj)

                HubSpotForm.convert_to_deal(_email, deals)

            tm.sleep(5)

    @pf.run_async_in_thread
    def handle_paging_next(self, request):
        HubSpotDealCron().get(request)

    @pf.run_async_in_thread
    def write_deal_to_sheet(self, obj):
        try:
            influencer = Influencer.objects.filter(influencer_id=self.influencer_id).first()
            post_to_tracking_hubspot(
                gsheet_id=influencer.gsheet_id,
                worksheet=1,
                email=obj.get('email'),
                deal_name=obj.get('dealname'),
                hs_forecast_amount=obj.get('hs_forecast_amount'),
                create_date=obj.get('createdate'),
                deal_stage=obj.get('dealstage'),
                close_date=obj.get('closedate'),
            )
        except Influencer.DoesNotExist:
            logger.warning(f'Influencer does not exist')


class ClearCRMLead(View):
    @pf.run_async_in_thread
    def handle(self):
        try:
            start_time = tm.time()
            insert_query = """insert into zohoelsa_leadshistory (id, membership, name, email, phone, lead_source, address, "CRMID", deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, data)
select id, membership, substring(name, 1, 30), email, substring(phone, 1, 11), substring(lead_source, 1, 30), substring(address, 1, 100), "CRMID", deal_id, substring(utm_source, 1, 100), substring(utm_campaign, 1, 100), substring(utm_term, 1, 100), substring(utm_content, 1, 100), substring(facebook_adset, 1, 100), discount_code, created, extra_col, data from zohoelsa_leads zl
where zl.created <= %s"""
            delete_query = """DELETE from zohoelsa_leads zl
where zl.created <= %s"""
            today = timezone.now()
            previous_week = today - timedelta(days=7)
            query_params = [previous_week.strftime('%Y-%m-%d')]
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(insert_query, query_params)
                    cursor.execute(delete_query, query_params)
            stop_time = tm.time()
            last_run = stop_time - start_time
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearCRMLead', f'Timing: {last_run}s', bcc_to_admins=False)
        except:
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearCRMLead', f'exception: {traceback.format_exc()}',
                            bcc_to_admins=False)

    def get(self, request):
        self.handle()
        return HttpResponse(json.dumps({'status': 'called'}), content_type='application/json', status=200)


class ClearCRMLeadFake(View):
    @pf.run_async_in_thread
    def handle(self):
        try:
            start_time = tm.time()
            insert_query = """insert into zohoelsa_leadsfakehistory (id, membership, name, email, phone, lead_source, address, crmid_fake, deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, extra_crmid, flag, data)
select id, membership, substring(name, 1, 30), email, substring(phone, 1, 11), lead_source, address, crmid_fake, deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, extra_crmid, flag, data from zohoelsa_leadsfake zl
where zl.created <= %s"""
            delete_query = """DELETE from zohoelsa_leadsfake zl
where zl.flag = %s"""
            today = timezone.now()
            previous_week = today - timedelta(days=30)
            query_params = [previous_week.strftime('%Y-%m-%d')]
            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(insert_query, query_params)
                    cursor.execute(delete_query, [True])
            stop_time = tm.time()
            last_run = stop_time - start_time
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearCRMLeadFake', f'Timing: {last_run}s', bcc_to_admins=False)
        except:
            email.send_mail(settings.ADMIN_MAILS, '[CRON] ClearCRMLeadFake', f'exception: {traceback.format_exc()}',
                            bcc_to_admins=False)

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


class CRMInsertLeadFake(View):
    @pf.run_async_in_thread
    def handle(self):
        try:
            insert_query = f"""
                SELECT
                    id, membership as package, name, email, phone, lead_source, utm_source, utm_campaign, utm_term, utm_content, discount_code as prefix, data->>'Amount' as amount, data->>'Discount_Code_Selling_Price' as discount_code, data->>'Package_Name' as package_name, data->>'order_info' as amount_dict
                FROM zohoelsa_leadsfake zlf
                WHERE zlf.flag = %s
                LIMIT 10
            """

            with transaction.atomic():
                with connection.cursor() as cursor:
                    cursor.execute(insert_query, [False])
                    leads = cursor.fetchall()
                    if not leads:
                        return HttpResponse("No records to export.")
                    with open(os.path.join(settings.MAIN_DIR, 'packages.json'), 'r') as _data:
                        try:
                            package_data = json.load(_data)
                        except:
                            return None
                    if not package_data:
                        ValueError("No package data from json!")

                    for lead in leads:
                        SUBFORM_DATA = {
                            "Order_Information" : []
                        }
                        if lead[14]:
                            record_id = lead[0]
                            order_info = json.loads(lead[14])
                            membership = lead[1]
                            quantity_dict = break_quantity_memberships(membership)

                            for package_name, amount in order_info.get("amount_dict", {}).items():
                                quantity = quantity_dict.get(package_name)
                                _amount = amount / quantity
                                pre_data = {
                                    "Created_By": "ELSA VIETNAM",
                                    "Package_Name": package_data.get(package_name),
                                    "Price": round(_amount, 2),
                                    "Quantity": quantity,
                                    "Total_Amount": amount
                                }
                                SUBFORM_DATA["Order_Information"].append(pre_data)

                            crm_insert_data = {
                                "data": [{
                                    "Package": lead[1][0:120],
                                    "Last_Name": lead[2],
                                    "Email": lead[3],
                                    "Phone": lead[4],
                                    "Lead_Source": lead[5],
                                    "UTM_Source": lead[6],
                                    "UTM_Campaign": lead[7],
                                    "UTM_Term": lead[8],
                                    "UTM_Content": lead[9],
                                    "Discount_Code_Selling_Price": lead[10],
                                    "Amount": int(float(lead[11])),
                                    "Discount_Code": lead[12],
                                    "Package_Name": lead[13][0:120],
                                    **SUBFORM_DATA
                                }]
                            }

                            try:
                                crm_id = create_lead_handler(crm_insert_data)

                                if crm_id:
                                    update_query = f"""
                                        UPDATE zohoelsa_leadsfake
                                        SET flag = TRUE
                                        WHERE id = %s
                                    """
                                    cursor.execute(update_query, [record_id])

                            except Exception as e:
                                logger.exception(f'create crm lead fail {lead[0]}')
                                raise e

        except Exception as e:
            raise e

    def get(self, request):
        self.handle()
        return HttpResponse(json.dumps({"message": "API called."}), status=200)

class AccessTradeCPQLCron(View):

    @staticmethod
    def is_qualified(reason):
        # https://elsacorp.atlassian.net/browse/WB-1743
        if reason.startswith('E2'):
            return True
        return False

    @pf.run_async_in_thread
    def handle(self):
        rows = AccessTradeCPQLModel.get_cron_check_records()
        if len(rows) < 1:
            return
        for row in rows:
            crm_id = row.crm_lead_id
            if row.qualified == 0:
                try:
                    lead_info = zoho.get_lead_by_lead_id(crm_id)
                    json_data = json.loads(lead_info)["data"][0]
                    row.qualified = 1 if self.is_qualified(json_data.get('CRM_Reason_V2')) else 0
                    row.re_checked = row.re_checked + 1
                    row.save()
                except Exception as e:
                    logger.exception(f'get_lead_by_lead_id {crm_id}')
                    row.re_checked = row.re_checked + 1
                    if row.update_history is not None:
                        row.update_history.update({
                            'get_crm_data': str(e)
                        })
                    else:
                        row.update_history = {
                            'get_crm_data': str(e)
                        }
                    row.save()
                    continue

            close = 'won' if row.qualified == 1 else 'lost'
            try:
                AccessTradeCPQL.close_order(row.crm_lead_id, close=close, conversion_id=row.accesstrade_conversion_id)
            except Exception as e:
                logger.exception('AccessTradeCPQLCron')
                row.update_history.update({
                    'close_order': str(e)
                })
                row.save()
                raise ValueError(f'AccessTradeCPQLCron {row.transaction_id}: {e}')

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
