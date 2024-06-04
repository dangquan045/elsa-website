import json
import logging
import os
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views import View
from elsawebsite.utils import zoho
from elsawebsite.utils.affiliate_tracking import get_class_cpql

logger = logging.getLogger(__name__)


class CrmInfo(View):
    def get_selected_fields(self, json_data, fields):
        if fields:
            return {
                key: json_data.get(key, '') for key in fields
            }
        else:
            return json_data

    def get(self, request):
        crm_id = request.GET.get('crm_id')
        crm_type = request.GET.get('crm_type', 'lead')
        crm_fields = request.GET.getlist('crm_fields[]', [])
        if not crm_id:
            return JsonResponse({'status': 'Error', 'message': 'Empty CRM ID'})
        try:
            if crm_type == 'lead':
                lead_info = zoho.cache_get_lead_by_lead_id(crm_id)
                crm_info = json.loads(lead_info)["data"][0]
                return JsonResponse(self.get_selected_fields(crm_info, crm_fields))
            if crm_type == 'deal':
                deal_info = zoho.cache_get_deal_from_deal_zoho(crm_id)
                if deal_info:
                    return JsonResponse(self.get_selected_fields(deal_info, crm_fields))
                return JsonResponse({'status': 'Error', 'message': 'No CRM data found'})
        except:
            logger.exception('get crm info')
            return JsonResponse({'status': 'Error', 'message': 'No CRM data found'})
        return JsonResponse({'status': 'Error', 'message': 'crm_type must be lead or deal'})


class WebhookZohoCrmReasonV2Change(View):

    def post(self, request):
        token_hook = request.POST.get('Token-Hook', '')
        lead_id = request.POST.get('lead_id', '')
        lead_source = request.POST.get('lead_source', '')
        crm_reason_v2 = request.POST.get('crm_reason_v2', '')

        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)

        if lead_source != settings.LEAD_SOURCE_ACCESSTRADE_CPQL:
            return HttpResponse(json.dumps(
                {'message': "ignored"}), content_type='application/json', status=200)
        if crm_reason_v2.startswith('E2'):
            _ = get_class_cpql(lead_source)
            res = _.close_order(lead_id, close='won', reason=crm_reason_v2)
            return HttpResponse(json.dumps(
                {'message': "processed"}), content_type='application/json', status=200)
        if crm_reason_v2.startswith('C3'):
            _ = get_class_cpql(lead_source)
            _.close_order(lead_id, close='lost', reason=crm_reason_v2)
            return HttpResponse(json.dumps(
                {'message': "processed"}), content_type='application/json', status=200)
        return HttpResponse(json.dumps(
            {'message': "ignored"}), content_type='application/json', status=200)


class SubformPackages(View):
    def get(self, request):
        package_data = {}
        with open(os.path.join(settings.MAIN_DIR, 'packages.json'), 'r') as _data:
            try:
                package_data = json.load(_data)
            except:
                package_data = {}
        return JsonResponse(package_data)
