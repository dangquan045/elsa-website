# import csv
# import random
# import re
# import os
# import uuid
# import subprocess
# import time as tm
# from urllib import parse
#
# import boto3
# import gspread
# import ast
#
# from boto3.dynamodb.conditions import Key
# from django.http import HttpResponse
# from django.shortcuts import render, redirect
# from datetime import timedelta, datetime, time
#
# from django.template import Template, RequestContext
# from django.utils import timezone
# from django.conf import settings
# from django.views import View
# from django.template.loader import get_template
#
# from api.campaign_models import VipWaitingList, CampaignRegistration, CampaignActionType
# from api.models import CodID, get_model, Gsheet, FreeVoucherPhoneLimit, ChatbotLead
# from discount.models import UniqueDiscountCode
# from elsawebsite import utils
# from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
# from elsawebsite.payment_views import NewPayPal
# from elsawebsite.utils import fpt, voucher_util, payment_portal, zoho_helpers
# from elsawebsite.utils.affiliate_tracking import Affiliate
# from elsawebsite.utils.gsheet import GsheetWriter
# # from zohoelsa.models import Leads
# from api.config import voucher_json, prices, discount
# from helper import profile as pf
# from elsawebsite.utils import (
#     send_to_fpt_cod, Shipment,
#     zoho, s3, email
# )
# from api.models import (
#     LCProvinceModel,
#     LCDistrictModel, LCWardModel
# )
# from elsawebsite.utils.throttling import real_ip
# from elsawebsite.baseviews import BasePaymentViewVN, MultiMembership, BaseView
#
# from third_parties.hubspot_tool import HubSpotTool
# from third_parties.hubspot_tool.exceptions import DuplicateDataError
#
# from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
# import hashlib
# import json
# import logging
# import requests
# from elsawebsite.elsa_dw.facebook.ads.postback_events import postback_data_to_facebook_pixels
# from zohoelsa.models import LeadsGlobal
# PAYPAL_METHOD = settings.PAYPAL_METHOD
# logger = logging.getLogger(__name__)
#
# class HealthChecker(View):
#     @staticmethod
#     def notify(url_path, status_code, message):
#         # pandora
#         webhook_url = 'https://hooks.slack.com/services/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'
#         # construct slack attachment detail fields
#         attachments = [
#             {
#                 'title': 'Website Health Checker',
#                 'color': 'danger',
#                 'fields': [
#                     {
#                         "title": "Services",
#                         "value": url_path,
#                         "short": True,
#                     },
#                     {
#                         "title": "Status Code",
#                         "value": status_code,
#                         "short": True,
#                     }
#                 ],
#             },
#
#         ]
#         attachments.append({
#             'color': 'danger',
#             'text': message + '\n @Khoa @Linh Luong  @louis (Hung Vu) @Duc Tran @Hong Tran @MinhPN',
#             'ts': tm.time(),
#         })
#         # construct main text
#
#         data = {
#             'payload': json.dumps({'text': '----------------', 'attachments': attachments}),
#         }
#         r = requests.post(webhook_url, data=data)
#         pass
#
#     def get(self, request):
#         try:
#             lpr = subprocess.Popen(
#                 ['curl', '-s', '-o', '/dev/null', '-w', '"%{http_code}"',
#                  'https://elsaspeak.com/vn'],
#                 shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
#             res = lpr.communicate()
#             res = res[0].decode()
#             if res not in ('"200"', '"302"'):
#                 self.notify('https://elsaspeak.com/vn', res,
#                             ':scream: Các anh dev đẹp giai ơi, '
#                             'em không vào dc https://elsaspeak.com/vn')
#                 return HttpResponse(json.dumps({
#                     'job': 'finish 1',
#                 }), content_type='application/json', status=200)
#
#             lpr = subprocess.Popen(
#                 ['curl', '-s', '-o', '/dev/null', '-w', '"%{http_code}"',
#                  '-d', '"name=DEV TEST&phone=0814538798&email=hung.vu@elsanow.io&membership=lifetime_membership"',
#                  '-X', 'POST', 'https://elsaspeak.com/payment/new-payment',
#                  ]
#                 , shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
#             res = lpr.communicate()[0].decode()
#             if res not in ('"200"', '"302"'):
#                 self.notify('https://elsaspeak.com/payment/new-payment', res,
#                             ':scream: Các anh dev đẹp giai ơi, em không submit dc form')
#                 return HttpResponse(json.dumps({
#                     'job': 'finish 2',
#                 }), content_type='application/json', status=200)
#             self.notify('Website', '200', 'Website có vẻ vẫn ổn đó các anh giai.:beers:')
#             return HttpResponse(json.dumps({
#                 'job': 'finish 3',
#             }), content_type='application/json', status=200)
#         except:
#             self.notify('Website', 500, ':scream: Unknown')
#             logger.exception('Health checker')
#             return HttpResponse(json.dumps({
#                 'job': 'finish 4',
#             }), content_type='application/json', status=200)



# class LeadToDealView(View):
#
#     def post(self, request):
#         logger.info(
#             '/api/lead-to-deal :: POST {}'.format(dict(request.POST)))
#         return HttpResponse(json.dumps(
#             {'msg': 'Get deal information'}), content_type='application/json', status=200)
#
#     def process(self, request):
#         try:
#             token_hook = request.POST.get('Token-Hook', '')
#             lead_id = request.POST.get('lead_id', '')
#             deal_id = request.POST.get('deal_id', '')
#             logger.info(
#                 f'/api/lead-to-deal :: Lead id: "{lead_id}" and  Deal id: "{deal_id}" and token_hook: "{token_hook}"')
#             if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
#                 logger.warning('/api/lead-to-deal :: Token hook is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "invalid hash"}), content_type='application/json', status=401)
#
#             if (
#                 lead_id == ''
#                 or deal_id == ''
#             ):
#                 logger.warning('/api/lead-to-deal :: Lead id or Deal id is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "lead id or deal id is not exist"}), content_type='application/json', status=400)
#
#             try:
#                 Leads.objects.filter(CRMID=lead_id, deal_id__isnull=True).update(deal_id=deal_id)
#             except Exception as e:
#                 logger.exception(f'/api/lead-to-deal :: Update deal id into Leads fail with lead_id: {lead_id}')
#                 return HttpResponse(json.dumps(
#                     {'msg': str(e)}), content_type='application/json', status=500)
#             logger.info('/api/lead-to-deal :: Update deal id into Leads successfully')
#             return HttpResponse(json.dumps(
#                 {'msg': 'Update dead_id successfully'}), content_type='application/json', status=200)
#         except Exception as e:
#             logger.exception('/api/lead-to-deal :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=500)


# class IntegrationChatBotView(View):
#
#     def post(self, request):
#         try:
#             # token_hook = request.headers.get('Token-Hook')
#             # if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
#             #     logger.warning('/api/integration-chatbotl :: Token hook is not exist')
#             #     return HttpResponse(json.dumps(
#             #         {'msg': "invalid hash"}), content_type='application/json', status=401)
#             data = request.POST.dict()
#             if not data:
#                 try:
#                     data = json.loads(request.body.decode('utf-8'))
#                 except:
#                     logger.warning('/api/integration-chatbotl :: No data found')
#                     return HttpResponse(json.dumps(
#                         {'msg': "invalid data"}), content_type='application/json', status=400)
#             # TODO: @Tomia create crm lead here
#             lead_id = ''
#             try:
#                 ChatFuelModel.objects.create(
#                     messenger_user_id=data['messenger_user_id'],
#                     first_name=data['first_name'],
#                     last_name=data['last_name'],
#                     gender=data['gender'],
#                     phone_number=data['phone_number'],
#                     package=data['package'],
#                     label=data['label'],
#                     email=data['email'],
#                     ref=data['ref'],
#                     original_ref=data['original_ref'],
#                     timezone=data['timezone'],
#                     locale=data['locale'],
#                     source=data['source'],
#                     last_seen=data['last_seen'],
#                     signed_up=data['signed_up'],
#                     last_visited_block_name=data['last_visited_block_name'],
#                     last_visited_block_id=data['last_visited_block_id'],
#                     last_clicked_button_name=data['last_clicked_button_name'],
#                     status="New",
#                     promotion=data['promotion'],
#                     plugin=data.get('plugin', '')[:300],
#                     CRMID=lead_id
#                 )
#             except KeyError as e:
#                 msg = f'Wrong/Missing key!!!!!!!! {e}'
#                 logger.error(msg)
#                 return HttpResponse(json.dumps(
#                     {'msg': msg}), content_type='application/json', status=400)
#             except Exception as e:
#                 logger.exception('/api/integration-chatbot')
#                 return HttpResponse(json.dumps(
#                     {
#                         'msg': 'Can not save to database {}'.format(e),
#                     }), content_type='application/json', status=500)
#
#             return HttpResponse(json.dumps(
#                 {
#                     'msg': 'Success'
#                 }), content_type='application/json', status=200)
#         except Exception as e:
#             logger.exception('/api/integration-chatbot :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=500)