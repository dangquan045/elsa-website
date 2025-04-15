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
import urllib.parse
from elsawebsite.utils import s3
import requests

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
            _date_start = request.GET.get('start_time')
            _date_end = request.GET.get('end_time')
            if not _date_start and not _date_end:
                _date_end = datetime.now(timezone.utc).replace(tzinfo=pytz.utc).replace(microsecond=0)
                _date_start = _date_end - timedelta(days=1)
                date_start = _date_start.isoformat()
                date_end = _date_end.isoformat()
            else:
                date_start = self.format_iso_date(_date_start)
                date_end = self.format_iso_date(_date_end)

            res_search_lead = zoho.search_ichannels_lead(date_start, date_end)
            res_search_deal = zoho.search_ichannels_deal(date_start, date_end)
            package_data = s3.get_subform_packages()
            lead_orders =  []
            deal_orders =  []

            if res_search_lead:
                res_lead_data = json.loads(res_search_lead)
                if len(res_lead_data["data"]):
                    for lead in res_lead_data["data"]:
                        bid = ["2217_2"]
                        if " and " in lead.get("Package", ""):
                            lead_res = zoho.cache_get_lead_by_lead_id(lead["id"])
                            lead_info = json.loads(lead_res)["data"][0]
                            order_infomation = lead_info.get("Order_Information", [])
                            if len(order_infomation) > 0:
                                gname = "|".join([urllib.parse.quote(item.get("Package_Name")) for item in order_infomation])
                                gno = "|".join([urllib.parse.quote(list(package_data.keys())[list(package_data.values()).index(item.get("Package_Name"))]) for item in order_infomation])
                                bid = bid * len(order_infomation)
                            else:
                                gname = gno = ""
                        else:
                            package_name = lead.get("Package", "").split(" x ")[1] if " x " in lead.get("Package") else lead.get("Package")
                            _gno = package_name.strip() if package_name.strip() in package_data else list(package_data.keys())[list(package_data.values()).index(package_name.strip())]
                            gno = urllib.parse.quote(_gno) if _gno else ""
                            _gname = lead.get("Package_Name", "")
                            gname = urllib.parse.quote(_gname) if _gname else ""

                        datetime_str = lead.get("Created_Time")
                        status = "0" # Undefined
                        try:
                            dt = datetime.fromisoformat(datetime_str)
                        except AttributeError:
                            dt = datetime.strptime(datetime_str, "%Y-%m-%dT%H:%M:%S%z")
                        time_to_check = dt + timedelta(days=30)
                        current_datetime = datetime.now(timezone.utc)
                        if time_to_check < current_datetime:
                            deal_convert = lead.get("Converted_Deal", None)
                            if deal_convert and deal_convert.get("id"):
                                status = "1" # Success
                            else:
                                status = "2" # Fail

                        formatted_datetime = dt.strftime('%Y-%m-%d %H:%M:%S')
                        order_item = [
                            formatted_datetime, #date
                            lead.get("invite_id", ""), #gid
                            lead["id"], #oid
                            status, #order_status
                            "", #amount
                            "|".join(bid), #bid
                            "", #unique
                            "", #other
                            "", #unit
                            "", #msub1
                            "", #msub2
                            "", #msub3
                            gno, #gno
                            gname, #gname
                        ]
                        lead_orders.append(",".join(order_item))

            if res_search_deal:
                res_deal_data = json.loads(res_search_deal)
                try:
                    headers = {
                        "Content-Type": "application/json"
                    }
                    response = requests.get(f"{settings.DOMAIN}/config/get/global", headers)
                    ratio = 777
                    if response.status_code == 200:
                        ratio = response.json().get("TWDVND", 777)
                except Exception as e:
                    pass

                if len(res_deal_data["data"]):
                    for deal in res_deal_data["data"]:
                        bid = ["2217_1"]
                        if " and " in deal.get("Package", ""):
                            deal_res = zoho.cache_get_deal_from_deal_zoho(deal["id"])
                            deal_info = json.loads(deal_res)["data"][0]
                            order_infomation = deal_info.get("Order_Information", [])
                            if len(order_infomation) > 0:
                                amount = "|".join([str(item.get("Price")/ratio) for item in order_infomation])
                                gname = "|".join([urllib.parse.quote(item.get("Package_Name")) for item in order_infomation])
                                gno = "|".join([urllib.parse.quote(list(package_data.keys())[list(package_data.values()).index(item.get("Package_Name"))]) for item in order_infomation])
                                bid = bid * len(order_infomation)
                            else:
                                amount = gname = gno = ""
                        else:
                            amount = str(deal.get("Amount")/ratio)
                            package_name = deal.get("Package", "").split(" x ")[1] if " x " in deal.get("Package") else deal.get("Package")
                            gno = urllib.parse.quote(package_name.strip()) if package_name.strip() in package_data else urllib.parse.quote(list(package_data.keys())[list(package_data.values()).index(package_name.strip())])
                            gname = urllib.parse.quote(deal.get("Package_Name", deal.get("Package_sold", "")))
                        
                        cps_status = "0" # Undefined
                        datetime_str = deal.get("Created_Time")
                        deal_stage = deal.get("Stage")
                        try:
                            dt = datetime.fromisoformat(datetime_str)
                        except AttributeError:
                            dt = datetime.strptime(datetime_str, "%Y-%m-%dT%H:%M:%S%z")
                        time_to_check = dt + timedelta(days=30)
                        current_datetime = datetime.now(timezone.utc)
                        if time_to_check < current_datetime:
                            if deal_stage == "Closed Won":
                                cps_status = "1" # Success
                            else:
                                cps_status = "2" # Fail
                        formatted_datetime = dt.strftime('%Y-%m-%d %H:%M:%S')
                        order_item = [
                            formatted_datetime, #date
                            deal.get("invite_id", ""), #gid
                            deal.get("Invoice_ID", deal.get("crm_lead_id")), #oid
                            cps_status, #order_status
                            amount, #amount
                            "|".join(bid), #bid
                            "", #unique
                            "", #other
                            "TWD", #unit
                            "", #msub1
                            "", #msub2
                            "", #msub3
                            gno, #gno
                            gname, #gname
                        ]
                        deal_orders.append(",".join(order_item))
                    # print(f"list order: {deal_orders}")
            return HttpResponse("\n".join(lead_orders + deal_orders), content_type="text/plain")
        except Exception as e:
            raise e
            # return JsonResponse({"message": str(e)})
    
    def format_iso_date(self, input_date: str):
        date_obj = datetime.strptime(input_date, "%Y-%m-%d")
        utc_date = date_obj.replace(tzinfo=pytz.UTC)
        my_date = utc_date + timedelta(hours=23, minutes=59, seconds=59)
        return my_date.isoformat()
