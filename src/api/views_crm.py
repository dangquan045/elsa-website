import json
import logging
from django.http import JsonResponse
from django.views import View
from elsawebsite.utils import zoho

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
                lead_info = zoho.get_lead_by_lead_id(crm_id)
                crm_info = json.loads(lead_info)["data"][0]
                return JsonResponse(self.get_selected_fields(crm_info, crm_fields))
            if crm_type == 'deal':
                crm_info = zoho.get_deal_from_deal_zoho(crm_id)
                if crm_info:
                    return JsonResponse(self.get_selected_fields(crm_info, crm_fields))
                return JsonResponse({'status': 'Error', 'message': 'No CRM data found'})
        except:
            logger.exception('get crm info')
            return JsonResponse({'status': 'Error', 'message': 'No CRM data found'})
        return JsonResponse({'status': 'Error', 'message': 'crm_type must be lead or deal'})
