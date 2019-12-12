import datetime
import json
import logging
import requests
import urllib
import csv
import hashlib
import uuid
import base64
import pytz
import re

from dhl import views as dhl
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect)
from django.utils import timezone
from django.utils.http import is_safe_url
from django.conf import settings
from zohoelsa.models import Token, Leads
from elsawebsite.utils import (
	MappingURLWeb, get_token, refresh_token, get_lead_by_lead_id
)

logger = logging.getLogger('logdna')


class TestZoho(View):

	def get(self, request):
		return render(request, 'vn/pay_now_payment_GET.html')


class GiaoHang(View):

	def get_client_info(self, record_id, token):
		client_info = {}
		url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
		headers = {"Authorization": "Zoho-oauthtoken " + token}
		try:
			response = requests.get(url, headers=headers)
			json_response = json.loads(response.text)['data'][0]
			client_info["membership"] = json_response['Package_sold']
			client_info["pick_address"] = json_response["Pick_up_address_N_i_l_y_h_ng"]
			client_info["client_name"] = json_response['Contact_Name']['name']
			client_info["client_city"] = json_response['City_Th_nh_Ph']
			client_info["client_district"] = json_response['District_Qu_n_Huya_n']
			client_info["client_ward"] = json_response['Ward_Ph_ng_X1']
			client_info["tel"] = json_response["Phone_number"]
			client_info["amount"] = json_response["Amount"]
			client_info["address"] = json_response["Address"]
			client_info["pick_name"] = json_response["Pick_Name"]
			client_info["pick_tel"] = json_response["Pick_Tel"]
		except Exception as e:
			logger.error(
				"get_client_info(): getting record ID from zoho failed: ", response.text, e)
		return client_info

	def post_to_giaohang(self, client_info, record_id):

		# post new order to giaohang
		url = "https://services.giaohangtietkiem.vn"
		endpoint = "/services/shipment/order/?ver=1.5"

		headers = {"Token": "500C963d485094512cB4365DD2BB829FAe488a5c",
				   "Content-Type": "application/json"}
		data = {
			"products": [{"name": client_info["membership"], "quantity": 1, "weight": .01}],
			"order": {
				"id": record_id,
				"pick_name": client_info["pick_name"],
				"pick_address": client_info["pick_address"],
				"pick_province": "TP. Ho Chi Minh",
				"pick_district": "Quan Binh Thanh",
				"pick_ward": "Phuong 22",
				"pick_tel": client_info["pick_tel"],
				"name": client_info["client_name"],
				"province": client_info["client_city"],
				"district": client_info["client_district"],
				"address": client_info["address"],
				"tel": client_info["tel"],
				"is_freeship": "1",
				"pick_money": client_info["amount"],
			}
		}
		try:
			giaohang_response = requests.post(url + endpoint, json=data, headers=headers)
			# giaohang_status = json.loads(giaohang_response.text)['success']
		except Exception as e:
			logger.error("Post to giaohang failed: " + e +
						 " . Response:  " + giaohang_response)
		return giaohang_response

	def post_to_dhl(self, client_info, record_id):
		dhl_response = dhl.dhl_driver(client_info, record_id)
		return dhl_response

	def get(self, request):
		return render(request, 'vn/giaohang.html')

	def post(self, request):
		shipment_company = request.POST.get('shipping_company')
		records = request.POST.get('record_id')
		record_ids = records.split(",")

		# strip white space
		record_ids = [id.strip() for id in record_ids]
		fail_records = {}
		status = "Success"
		error = ""
		labels = []
		try:
			# get data from zoho
			try:
				token = get_token()
				logger.info("Access token: %s" % token)
			except Exception as e:
				token = refresh_token()
				logger.error("Error getting token: %s. New Token: %s" % (e, token))
			for record_id in record_ids:
				if record_id != '':
					try:
						client_info = self.get_client_info(record_id, token)
						if shipment_company == 'ghtk':
							shipment_response = self.post_to_giaohang(client_info, record_id)
							shipment_status = json.loads(shipment_response.text)['success']
							# error posting to giaohang
							if shipment_status == False:
								try:
									error = json.loads(shipment_response.text)['error']['code']
								except:
									error = json.loads(shipment_response.text)['message']
								fail_records[record_id] = error
								status = "Fail"
						elif shipment_company == 'dhl':
							shipment_response = self.post_to_dhl(client_info, record_id)
							shipment_status = json.loads(shipment_response.text)[
								'labelResponse']['bd']['responseStatus']['code'] == '200'
							label_content = json.loads(shipment_response.text)[
								'labelResponse']['bd']['labels'][0]['content']
							labels.append(label_content)

							if not shipment_status:
								error = json.loads(shipment_response.text)[
									'labelResponse']['bd']['labels'][0]['responseStatus']['messageDetails']
								fail_records[record_id] = error
								status = "Fail"
					except Exception as e:
						status = "Fail"
						error = e
						fail_records[record_id] = error
			return render(request, 'vn/giaohang.html', {"status": status, "msg": fail_records, "error": status, "labels": labels})
		except Exception as e:
			logger.error("Error posting shipment: %s" % e)
			return render(request, 'vn/giaohang.html', {"status": "Fail", "msg": e})


class UpdateShipment(View):
	def get(self, request):
		try:
			token = get_token()
		except Exception as e:
			logger.error(e)
			token = refresh_token()
		return render(request, 'vn/giaohang.html')

	def post(self, request):
		try:
			# get data from zoho
			try:
				token = get_token()
			except Exception as e:
				logger.error("update shipment failed to get token from database", e)
				token = refresh_token()

			status_code = int(request.POST.get('status_id'))
			record_id = request.POST.get('partner_id')
			logger.info("GHTK status code: %s record_id: %s" % (status_code, record_id))

			if status_code == -1:
				status = "Hủy đơn hàng"
			elif status_code == 1:
				status = "Chưa tiếp nhận"
			elif status_code == 2:
				status = "Đã tiếp nhận"
			elif status_code == 3:
				status = "Đã lấy hàng/Đã nhập kho"
			elif status_code == 4:
				status = "Đã điều phối giao hàng/Đang giao hàng"
			elif status_code == 5:
				status = "Đã giao hàng/Chưa đối soát"
			elif status_code == 6:
				status = "Đã đối soát"
			elif status_code == 7:
				status = "Không lấy được hàng"
			elif status_code == 8:
				status = "Hoãn lấy hàng"
			elif status_code == 9:
				status = "Không giao được hàng"
			elif status_code == 10:
				status = "Delay giao hàng"
			elif status_code == 11:
				status = "Đã đối soát công nợ trả hàng"
			elif status_code == 12:
				status = "Đã điều phối lấy hàng/Đang lấy hàng"
			elif status_code == 13:
				status = "Đơn hàng bồi hoàn"
			elif status_code == 20:
				status = "Đang trả hàng (COD cầm hàng đi trả)"
			elif status_code == 21:
				status = "Đã trả hàng (COD đã trả xong hàng)"
			elif status_code == 123:
				status = "Shipper báo đã lấy hàng"
			elif status_code == 127:
				status = "Shipper (nhân viên lấy/giao hàng) báo không lấy được hàng"
			elif status_code == 128:
				status = "Shipper báo delay lấy hàng"
			elif status_code == 45:
				status = "Shipper báo đã giao hàng"
			elif status_code == 49:
				status = "Shipper báo không giao được giao hàng"
			elif status_code == 410:
				status = "Shipper báo delay giao hàng"
			else:
				status = "Undetermined"
			url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
			logger.info("GHTK update status: %s" % status)
			try:
				reason = request.POST.get('reason')
				data = {
					"data": [
						{
							"Delivery_Status": status,
							"Reason_1": reason,
						}
					],
					"wf_trigger": "true"
				}
			except Exception as e:
				logger.error(e)

			headers = {"Authorization": "Zoho-oauthtoken " + token}
			response = requests.put(url, json=data, headers=headers)
			logger.info("update shipment response {}".format(response.text))

			return render(request, 'vn/giaohang.html')
		except Exception as e:
			logger.error("Update Shipment error: ", e)
			return HttpResponse(status=500)


class Zoho(View):
	def get(self, request):
		return render(request, 'vn/giaohang.html')

	def post(self, request):
		record_id = request.POST.get('record_id')
		street = request.POST.get('Street')
		url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id

		OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
		headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
		data = {
			"data": [{"Street": street, }],
			"wf_trigger": "true"
		}
		response = requests.put(url, json=data, headers=headers)
		logger.info("Zoho update response.text: %s" % response.text)
		return render(request, 'vn/pay_now_payment_GET.html')


class Statistics(View):
	def get(self, request):
		return render(request, 'crm/login.html')

	def post(self, request):
		email = request.POST.get('email', '')
		password = request.POST.get('password', '')
		if email == settings.CRM_LOGIN_EMAIL and password == settings.CRM_LOGIN_PASSWORD:
			return render(request, 'crm/statistics.html')
		else:
			return render(request, 'crm/login.html')


class ChechLead(View):

	def get(self, request):
		return render(request, 'crm/login.html')


	def post(self, request):
		email = request.POST.get('email', '')
		password = request.POST.get('password', '')
		if email == settings.TELESALE_LOGIN_EMAIL and password == settings.TELESALE_LOGIN_PASSWORD:
			return render(request, 'crm/check-lead.html')
		else:
			return render(request, 'crm/login.html')


def _export_csv(leads):
	output = []
	response = HttpResponse(content_type='text/csv')
	writer = csv.writer(response)
	writer.writerow(['Membership', 'Name', 'Phone', 'Email', 'Lead source',
					 'Address', 'CRMID', 'UTM source', 'UTM campaign',
					 'Facebook adset', 'Created'])
	for lead in leads:

		output.append([lead.membership,
					   lead.name, lead.phone,
					   lead.email, lead.lead_source,
					   lead.address, lead.CRMID,
					   lead.utm_source, lead.utm_campaign,
					   lead.facebook_adset, lead.created])
	writer.writerows(output)
	return response


class AjaxFilters(View):

	def get(self, request):
		phone = request.GET.get('phone', '')
		facebook_adset = request.GET.get('facebook_adset', '')
		lead_source = request.GET.get('lead_source', '')
		start_date = request.GET.get('start_date')
		end_date = request.GET.get('end_date')
		time_zone = request.GET.get('time_zone', 'Asia/Ho_Chi_Minh')
		type = request.GET.get('type_filter', 'json')
		try:
			date_time_obj = datetime.datetime.strptime(start_date, '%m/%d/%Y')
			created = date_time_obj
			end_date_time_obj = datetime.datetime.strptime(end_date, '%m/%d/%Y')
			end_date = end_date_time_obj
		except Exception as e:
			created = timezone.now()
			end_date = timezone.now()



		tz = pytz.timezone(time_zone)
		created = timezone.make_aware(created, tz)
		end_date = timezone.make_aware(end_date, tz)
		leads = Leads.objects.filter(phone__contains=phone,
									 facebook_adset__contains=facebook_adset,
									 utm_source__contains=lead_source,
									 created__range=(created, end_date)).order_by('-created').all()
		if type == 'json':
			dataLists = []
			for lead in leads:
				row = {}
				row[0] = lead.membership
				row[1] = lead.name
				row[2] = lead.phone
				row[3] = lead.email
				row[4] = lead.lead_source
				row[5] = lead.address
				row[6] = lead.CRMID
				row[7] = lead.utm_source
				row[8] = lead.utm_campaign
				row[9] = lead.facebook_adset
				row[10] = lead.created.strftime("%d/%m/%Y %H:%M %p")
				row[11] = '<a href="/payment-lead/%s" target="_blank">Link Payment</a>'%lead.CRMID
				dataLists.append(row)

			return HttpResponse(json.dumps({'data' : dataLists}), content_type='application/json')
		else:
			return _export_csv(leads)


class RedirectWebView(View):

	def switch_url(self, type_lang, path):
		if 'vi' in path:
			if type_lang in ['ja', 'en']:
				redirect_url = MappingURLWeb(type_lang, path).get_url_en()
			else:
				redirect_url = MappingURLWeb(type_lang, path).get_url_vi()
		else:
			if type_lang in ['ja', 'en']:
				if 'en' in path:
					redirect_url = path.replace('en', 'ja')
				else:
					redirect_url = path.replace('ja', 'en')
			if type_lang == 'vi':
				redirect_url = MappingURLWeb(type_lang, path).get_url_vi()
				
		return redirect_url

	def post(self, request):
		request_path = request.POST.get('request_path')
		language_select = request.POST.get('language')

		get_method = self.switch_url(language_select, request_path)
		return redirect(get_method)
