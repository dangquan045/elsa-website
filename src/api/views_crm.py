import json
import logging
import os
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views import View
from elsawebsite.utils import zoho
from datetime import datetime, timezone, timedelta
from elsawebsite.utils.affiliate_tracking import get_class_cpql
import pytz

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
    
class SearchIchannelsLeads(View):
    def get(self, request):
        try:
            _date_start = request.GET.get('date_start')
            _date_end = request.GET.get('date_end')
            if not _date_start and not _date_end:
                _date_end = datetime.now(timezone.utc).replace(tzinfo=pytz.utc).replace(microsecond=0)
                _date_start = _date_end - timedelta(days=1)
                date_start = _date_start.isoformat()
                date_end = _date_end.isoformat()
            else:
                date_start = self.format_iso_date(_date_start)
                date_end = self.format_iso_date(_date_end)

            res = zoho.get_ichannels_lead(date_start, date_end)
            if res:
                return JsonResponse(json.loads(res))
            return JsonResponse({})
        except:
            return JsonResponse(json.dumps({"message": "No data found."}))
    
    def format_iso_date(self, input_date: str):
        date_obj = datetime.strptime(input_date, "%Y-%m-%d")
        utc_date = date_obj.replace(tzinfo=pytz.UTC)
        my_date = utc_date + timedelta(hours=23, minutes=59, seconds=59)
        return my_date.isoformat()
