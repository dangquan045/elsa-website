from django.http import HttpResponse
from django.conf import settings
from django.views import View
from elsawebsite.utils import zoho_helpers

from elsawebsite.utils import (
    zoho
)

import json
import logging
import time

from elsawebsite.elsa_dw.facebook.ads.postback_events import postback_data_to_facebook_pixels

PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class PostbackLeadToFacebookPixels(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            lead_id = request.POST.get('lead_id', '')
            phone = request.POST.get('phone', '')
            lead_source = request.POST.get('lead_source', '')
            crm_status = request.POST.get('crm_status', '')
            sale_level = request.POST.get('sale_level', '')
            fbcid = request.POST.get('fbcid', None)  # non valuable
            fbpid = request.POST.get('fbpid', None)  # non valuable
            email = request.POST.get('email', '')
            fb_lead_id = request.POST.get('fb_lead_id', None)  # non valuable
            package = request.POST.get('package_sold', '')
            package = zoho.package_sold_to_membership(package)
            amount = request.POST.get('amount', '')
            payment_method = request.POST.get('payment_method', '')
            c = request.POST.get('city', None)
            city = zoho_helpers.remove_email_vietnamese_accent(c.strip()) if c else None
            user_agent = request.POST.get('user_agent', None)
            user_ip = request.POST.get('user_ip', None)

            postback_data_to_facebook_pixels(lead_id, phone, lead_source, crm_status, sale_level, fbcid, fbpid, email,
                                             fb_lead_id,
                                             package, amount, payment_method, city, user_agent, user_ip, "Lead")

            return HttpResponse(json.dumps({'msg': 'Postback Facebook Lead successfully'}),
                                content_type='application/json',
                                status=200)

        except Exception as ex:
            logger.exception("/api/postback_deal:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class PostbackDealToFacebookPixels(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            phone = request.POST.get('phone', '')
            lead_source = request.POST.get('lead_source', '')
            deal_stage = request.POST.get('deal_stage', '')
            sale_level = request.POST.get('sale_level', '')
            fbcid = request.POST.get('fbcid', None)  # non valuable
            fbpid = request.POST.get('fbpid', None)  # non valuable
            email = request.POST.get('email', '')
            fb_lead_id = request.POST.get('fb_lead_id', None)  # non valuable
            package_sold = request.POST.get('package_sold', '')
            package_sold = zoho.package_sold_to_membership(package_sold)
            amount = request.POST.get('amount', '')
            payment_method = request.POST.get('payment_method', '')
            c = request.POST.get('city', None)
            city = zoho_helpers.remove_email_vietnamese_accent(c.strip()) if c else None
            user_agent = request.POST.get('user_agent', None)
            user_ip = request.POST.get('user_ip', None)

            postback_data_to_facebook_pixels(deal_id, phone, lead_source, deal_stage, sale_level, fbcid, fbpid, email,
                                             fb_lead_id,
                                             package_sold, amount, payment_method, city, user_agent, user_ip, "Deal")

            return HttpResponse(json.dumps({'msg': 'Postback Facebook Deal successfully'}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception("/api/postback_deal:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class FailedDealNotification(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            phone = request.POST.get('phone', '')
            zoho.search_failed_deal(phone=phone, deal_id=deal_id)

            return HttpResponse(json.dumps({'msg': 'Send notification successfully'}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception("/api/failed_deal_notify:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class CloneDealFromDealLost(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            logger.info(f"clone_deal_from_deal_lost:: Processing deal_id {deal_id}")
            new_deal_id = zoho.clone_deal_from_deal(in_deal_id=deal_id)

            return HttpResponse(json.dumps({'msg': 'Clone new deal successfully',
                                            'new_deal_id': new_deal_id}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception(f"/api/clone_deal_from_deal_lost:: Server Error. Cause {str(ex)}")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class CheckDuplicatedAndJunkLead(View):

    @staticmethod
    def post(request):
        from elsawebsite.utils.zoho_services import search_lead_by_phone, search_lead_by_email
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            current_lead_id = request.POST.get('current_lead_id')
            current_lead_name = request.POST.get('current_lead_name')
            current_created_time = request.POST.get('current_created_time')
            current_lead_phone = request.POST.get('current_lead_phone')
            current_lead_email = request.POST.get('current_lead_email')

            if search_lead_by_phone(current_lead_id=current_lead_id, current_lead_name=current_lead_name,
                                    current_created_time=current_created_time, phone=current_lead_phone,
                                    email=current_lead_email):
                # Check phone
                return HttpResponse(json.dumps({'msg': f'{current_lead_id} was duplicated. Sent email to lead owner.'}),
                                    content_type='application/json', status=200)

            elif not search_lead_by_phone(current_lead_id=current_lead_id, current_lead_name=current_lead_name,
                                          current_created_time=current_created_time, phone=current_lead_phone,
                                          email=current_lead_email):

                if search_lead_by_email(current_lead_id=current_lead_id, current_lead_name=current_lead_name,
                                        current_created_time=current_created_time, phone=current_lead_phone,
                                        email=current_lead_email):

                    # Check email
                    return HttpResponse(
                        json.dumps({'msg': f'{current_lead_id} was duplicated. Sent email to lead owner.'}),
                        content_type='application/json', status=200)

            else:
                return HttpResponse(json.dumps({'msg': f'{current_lead_id} is unique.'}),
                                    content_type='application/json', status=200)

        except Exception as ex:
            logger.exception(f"api/check_duplicated_lead:: Server Error cause {str(ex)}")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)
