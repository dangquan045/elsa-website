import datetime
import json
import logging
import requests
import sys
import urllib
import csv
import hashlib
import uuid
import base64
import pytz
import re

from dhl import views as dhl
from dhl.models import Token
from datetime import datetime as dt
from dateutil.relativedelta import relativedelta
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect)
from django.core import serializers
from django.utils import timezone
from django.conf import settings
from zohoelsa.models import Token, Leads

def get_lead_by_lead_id(lead_id, token):
    url = "https://www.zohoapis.com/crm/v2/Leads/" + lead_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    response = requests.get(url, headers=headers)
    return response.text

def refresh_token():
    CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
    CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
    REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
    URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
    response = requests.post(URL)
    logging.info('Hit refresh token: %s' %response.text)
    print("hit refresh token: ", response.text)
    try:
        ACCESS_TOKEN = json.loads(response.text)["access_token"]
    except Exception as e:
        logging.exception(e)
        ACCESS_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"

    return ACCESS_TOKEN

def get_token():
    try:
        t = Token.objects.last()
        if t.is_expired():
            t.access_token = refresh_token()
            t.save()
    except Exception as e:
        t = Token(access_token=refresh_token())
        t.save()

    return t.access_token
    
def updateTempLeadId(record_id, headers, date):
    try:
        url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
        data = {
            "data": [{
                    "TempLeadId": record_id,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
        }
        response = requests.put(url, json=data, headers=headers)
    except Exception as e:
        logging.exception(e)

class TestZoho(View):
        def get(self, request):
            token = get_token()
            return render(request, 'vn/pay_now.html')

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
            print("exception %s" %e)
            logging.exception("get_client_info(): getting record ID from zoho failed: ", response.text, e)
        return client_info

    def post_to_giaohang(self, client_info, record_id):

        # post new order to giaohang
        url="https://services.giaohangtietkiem.vn"
        endpoint = "/services/shipment/order/?ver=1.5"

        headers={"Token": "500C963d485094512cB4365DD2BB829FAe488a5c", "Content-Type": "application/json"}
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
            print("Post to giaohang failed: %s Response: %s " %(e, giaohang_response))
            logging.exception("Post to giaohang failed: " + e + " . Response:  " + giaohang_response)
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
            except:
                token = refresh_token()
            print("token: ", token)
            for record_id in record_ids:
                print("record_id %s" %record_id)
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
                            shipment_status = json.loads(shipment_response.text)['labelResponse']['bd']['responseStatus']['code'] == '200'
                            label_content = json.loads(shipment_response.text)['labelResponse']['bd']['labels'][0]['content']
                            labels.append(label_content)
                            # print(base64.b64decode(label_content))

                            print(shipment_response.text)
                            if shipment_status == False:
                                error = json.loads(shipment_response.text)['labelResponse']['bd']['labels'][0]['responseStatus']['messageDetails']
                                fail_records[record_id] = error
                                status = "Fail"
                    except Exception as e:
                        status = "Fail"
                        error = e
                        fail_records[record_id] = error
            return render(request, 'vn/giaohang.html', {"status": status, "msg": fail_records, "error": status, "labels": labels})
        except Exception as e:
            print("==== error %s" %e)
            return render(request, 'vn/giaohang.html', {"status": "Fail", "msg": e})

class UpdateShipment(View):
    def get(self, request):
        try:
            token = get_token()
        except Exception as e:
            logging.exception(e)
            token = refresh_token()
        print("token", token)
        return render(request, 'vn/giaohang.html')

    def post(self, request):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        try:
            # get data from zoho
            try:
                token = get_token()
            except Exception as e:
                logging.exception("update shipment failed to get token from database", e)
                token = refresh_token()

            status_code = int(request.POST.get('status_id'))
            record_id = request.POST.get('partner_id')
            print("Status_code: ", status_code, ". Record_id: ", record_id)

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
            url= "https://www.zohoapis.com/crm/v2/Deals/" + record_id
            print("update status: ", status)
            try:
                reason = request.POST.get('reason')
                data= {
                    "data": [
                    {
                        "Delivery_Status": status,
                        "Reason_1": reason,
                    }
                    ],
                    "wf_trigger": "true"
                }
            except Exception as e:
                logging.exception(e)

            headers = {"Authorization": "Zoho-oauthtoken " + token}
            response = requests.put(url, json=data, headers=headers)
            logging.info("update shipment response {}".format(response.text))

            return render(request, 'vn/giaohang.html')
        except Exception as e:
            logging.exception("Update Shipment error: ", e)
            return HttpResponse(status=500)

class Zoho(View):
    def get(self, request):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        try:
            token = Payment.get_oauth_token(self)
        except Exception as e:
            logging.exception("Zoho error: ", e)

        return render(request, 'vn/giaohang.html')

    def post(self, request):
        record_id = request.POST.get('record_id')
        street = request.POST.get('Street')
        url="https://www.zohoapis.com/crm/v2/Leads/" + record_id

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [{"Street": street,}],
            "wf_trigger": "true"
        }
        response = requests.put(url, json=data, headers=headers)
        return render(request, 'vn/pay_now.html')

class NewPayment(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD'%(membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                            '<name>'+name+'</name>' \
                            '<phone>'+phone+'</phone>' \
                            '<address></address>' \
                            '<email>'+email+'</email>' \
                        '</customer>'

        xml_order = '<shops>' \
                        '<shop>' \
                            '<username>'+settings.PAYOO_USERNAME+'</username>' \
                            '<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
                            '<session>'+session.decode("utf-8") +'</session>' \
                            '<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
                            '<shop_domain>https://elsaspeak.com</shop_domain>' \
                            '<shop_back_url>'+shop_back_url+'</shop_back_url>' \
                            '<order_no>'+str(order_no)+'</order_no>' \
                            '<order_cash_amount>'+amount_order+'</order_cash_amount>' \
                            '<order_ship_date>'+order_ship_date+'</order_ship_date>' \
                            '<order_ship_days>0</order_ship_days>' \
                            '<order_description>'+order_description+'</order_description>' \
                            '<notify_url>'+notify_url+'</notify_url>' \
                            '<validity_time>'+validity_time+'</validity_time>' \
                            + customer_info +\
                        '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source', '')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code', 'TELVI')
            gclid_field = request.POST.get('gclid_field', '')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_content = request.POST.get('content')
            utm_term = request.POST.get('term')
        except Exception as e:
            logging.exception(e)


        check = Leads.objects.filter(phone=phone).last()
        if check and lead_source != 'AT':
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone,
                membership=membership, lead_source=lead_source, utm_source=utm_source,
                facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_content=utm_content, utm_term=utm_term
            )
            lead.save()
            logging.info("Sync lead to database")
        except Exception as e:
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Content": utm_content,
                "UTM_Term": utm_term,
                "GCLID_Field": gclid_field,
            }
            ]
        }
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '865000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)
            logging.info("Sync lead to ZohoCRM")

            json_data = json.loads(response.text)["data"][0]
            logging.info('json_data from Zoho CRM %s' % json_data)
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            logging.info('Update CRM ID to database')
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()



            return render(request, 'vn/pay_now.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'type': 'LEAD',
                'phone': phone,
                'record_id': id,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': discount_code,
                'payoo_checksum': payoo_checksum,
                'order_for_payoo': order_for_payoo,
                'is_mobile': is_mobile
            })
        except Exception as e:
            logging.error("Error when sync lead to ZohoCRM")
            logging.error(e)
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'type': 'LEAD',
                'memberships': memberships,
                'lead_source': lead_source,
                'order_for_payoo': order_for_payoo,
                'payoo_checksum': payoo_checksum,
                'discount_code': discount_code,
                'is_mobile': is_mobile
            })


class PaymentLead(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request, lead_id):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        if not lead_id:
            return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
        lead_info = get_lead_by_lead_id(lead_id, OAUTH_TOKEN)
        logging.info("User payment by Lead with lead_id %s" %lead_id)
        if lead_info:
            logging.info("User payment by Lead, lead info: %s" %lead_info)
            discount_code = 'TELVI'
            try:
                json_data = json.loads(lead_info)["data"][0]
                email = json_data['Email']
                membership = json_data['Package']
                name = json_data['Full_Name']
                phone = json_data['Phone']
                memberships = json_data['Package']
                lead_source = json_data['Lead_Source']

            except Exception as e:
                logging.exception(e)
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
            if not email:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))
            paypal_ID = '2PJCQ3AV6RLFA'


            amount_order = '1965000'
            order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
            if membership == 'one_year_credit':
                order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
                amount_order = '865000'
            if membership == 'six_months_credit':
                order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
                amount_order = '489000'
            if membership == 'three_months_credit':
                order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
                amount_order = '289000'
            if membership == 'one_month_credit':
                order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
                amount_order = '99000'
            is_mobile = False

            if self.isMobile(request):
                is_mobile = True

            try:
                order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                            lead_id, discount_code)

                payoo_key = settings.PAYOO_KEY.encode()

                payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
                return render(request, 'vn/pay_now.html',
                              {
                                  'paypal_ID': paypal_ID,
                                  'membership': membership,
                                  'name': name,
                                  'email': email,
                                  'type': 'LEAD',
                                  'phone': phone,
                                  'record_id': lead_id,
                                  'memberships': memberships,
                                  'lead_source': lead_source,
                                  'discount_code': discount_code,
                                  'payoo_checksum': payoo_checksum,
                                  'order_for_payoo': order_for_payoo,
                                  'is_mobile': is_mobile
                              })
            except Exception as e:
                logging.exception(e)

                order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                            lead_id, lead_source)

                payoo_key = settings.PAYOO_KEY.encode()

                payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
                return render(request, 'vn/pay_now.html',
                              {
                                  'paypal_ID': paypal_ID,
                                  'membership': membership,
                                  'record_id': lead_id,
                                  'name': name,
                                  'email': email,
                                  'type': 'LEAD',
                                  'phone': phone,
                                  'memberships': memberships,
                                  'lead_source': lead_source,
                                  'order_for_payoo': order_for_payoo,
                                  'payoo_checksum': payoo_checksum,
                                  'discount_code': discount_code,
                                  'is_mobile': is_mobile
                              })

        logging.info("can't get lead by id %s" % lead_id)
        return HttpResponseRedirect('/')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD'%(membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                            '<name>'+name+'</name>' \
                            '<phone>'+phone+'</phone>' \
                            '<address></address>' \
                            '<email>'+email+'</email>' \
                        '</customer>'

        xml_order = '<shops>' \
                        '<shop>' \
                            '<username>'+settings.PAYOO_USERNAME+'</username>' \
                            '<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
                            '<session>'+session.decode("utf-8") +'</session>' \
                            '<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
                            '<shop_domain>https://elsaspeak.com</shop_domain>' \
                            '<shop_back_url>'+shop_back_url+'</shop_back_url>' \
                            '<order_no>'+str(order_no)+'</order_no>' \
                            '<order_cash_amount>'+amount_order+'</order_cash_amount>' \
                            '<order_ship_date>'+order_ship_date+'</order_ship_date>' \
                            '<order_ship_days>0</order_ship_days>' \
                            '<order_description>'+order_description+'</order_description>' \
                            '<notify_url>'+notify_url+'</notify_url>' \
                            '<validity_time>'+validity_time+'</validity_time>' \
                            + customer_info +\
                        '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False



class PaymentInstapage(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        updateTempLeadId(record_id, headers, date)

        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s_LEAD'%(membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                            '<name>'+name+'</name>' \
                            '<phone>'+phone+'</phone>' \
                            '<address></address>' \
                            '<email>'+email+'</email>' \
                        '</customer>'

        xml_order = '<shops>' \
                        '<shop>' \
                            '<username>'+settings.PAYOO_USERNAME+'</username>' \
                            '<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
                            '<session>'+session.decode("utf-8") +'</session>' \
                            '<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
                            '<shop_domain>https://elsaspeak.com</shop_domain>' \
                            '<shop_back_url>'+shop_back_url+'</shop_back_url>' \
                            '<order_no>'+str(order_no)+'</order_no>' \
                            '<order_cash_amount>'+amount_order+'</order_cash_amount>' \
                            '<order_ship_date>'+order_ship_date+'</order_ship_date>' \
                            '<order_ship_days>0</order_ship_days>' \
                            '<order_description>'+order_description+'</order_description>' \
                            '<notify_url>'+notify_url+'</notify_url>' \
                            '<validity_time>'+validity_time+'</validity_time>' \
                            + customer_info +\
                        '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            tracking_instapage = request.GET.get('id')
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_content = request.POST.get('content')
            utm_term = request.POST.get('term')
        except Exception as e:
            tracking_instapage = 15002536
            logging.exception(e)

        # check = Leads.objects.filter(phone=phone).last()
        # if check:
        # 	now = timezone.now()
        # 	time_check = now - check.created
        # 	if time_check.days <= 14:
        # 		return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership,
                lead_source=lead_source, utm_source=utm_source,
                facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_content=utm_content, utm_term=utm_term
            )
            lead.save()
            logging.info("Sync lead from payment via Instapage to database")
        except Exception as e:
            logging.error("Error when lead to database")
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Content": utm_content,
                "UTM_Term": utm_term,
                "Account": account,
            }
            ]
        }
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '865000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            #sync lead to CRM
            response = requests.post(url, json=data, headers=headers)
            logging.info("Sync lead from payment via Instapage to ZohoCRM")
            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            logging.info("Update CRM ID from payment via Instapage to database")
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()


            return render(request, 'vn/pay_now_instapage.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'record_id': id,
                'tracking_instapage': tracking_instapage,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': discount_code,
                'payoo_checksum': payoo_checksum,
                'order_for_payoo': order_for_payoo,
                'is_mobile': is_mobile
            })
        except Exception as e:
            logging.error("Error when sync lead from payment via Instapage to ZohoCRM")
            logging.exception(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_instapage.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'tracking_instapage': tracking_instapage,
                'phone': phone,
                'memberships': memberships,
                'lead_source': lead_source,
                'order_for_payoo': order_for_payoo,
                'payoo_checksum': payoo_checksum,
                'discount_code': discount_code,
                'is_mobile': is_mobile
            })


class Payment(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method', '')
        city = request.GET.get('city', '')
        district = request.GET.get('district', '')
        ward = request.GET.get('ward', '')
        note = request.GET.get('note', '')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        updateTempLeadId(record_id, headers, date)
        if payment_method == 'CODPayment':
            payment_method = 'COD'
        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Payment_method": payment_method,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                    "City": city,
                    "District": district,
                    "Ward": ward,
                }],
                "wf_trigger": "true"
            }

            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/thank_pay_now.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    def post(self, request):


        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            city = request.POST.get('city', '')
            district = request.POST.get('district', '')
            ward = request.POST.get('ward', '')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_term = request.POST.get('term')
            utm_content = request.POST.get('content')

        except Exception as e:
            logging.exception(e)
            city = ''
            district = ''
            ward = ''

        check = Leads.objects.filter(phone=phone).last()
        if check:
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(
                email=email, name=name,
                phone=phone, membership=membership,
                lead_source=lead_source, utm_source=utm_source,
                facebook_adset=facebook_adset,
                utm_campaign=utm_campaign,
                utm_term=utm_term,
                utm_content=utm_content
            )
            lead.save()
        except Exception as e:
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Content": utm_content,
                "UTM_Term": utm_term,
                "Account": account,
                "City": city,
                "District": district,
                "Ward": ward,
            }
            ]
        }
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/thank_pay_now.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'record_id': id,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': lead_source
            })
        except Exception as e:
            logging.exception(e)
            return render(request, 'vn/thank_pay_now.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': lead_source
            })


class PaymentNew(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        updateTempLeadId(record_id, headers, date)

        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_new.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            tracking_instapage = request.GET.get('id')
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_term = request.POST.get('term')
            utm_content = request.POST.get('content')
        except Exception as e:
            tracking_instapage = 15002536
            logging.exception(e)

        # save lead to database
        try:
            lead = Leads(
                email=email, name=name, phone=phone,
                membership=membership, lead_source=lead_source,
                utm_source=utm_source, facebook_adset=facebook_adset,
                utm_campaign=utm_campaign,
                utm_term=utm_term,
                utm_content=utm_content
            )
            lead.save()
        except Exception as e:
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Term": utm_term,
                "UTM_Content": utm_content,
                "Account": account,
            }
            ]
        }

        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/pay_now_new.html',
            {
                'tracking_instapage' : tracking_instapage,
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'record_id': id,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': lead_source
            })
        except Exception as e:
            logging.exception(e)
            return render(request, 'vn/pay_now_new.html',
            {
                'tracking_instapage' : tracking_instapage,
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': lead_source
            })

class AjaxPayment(View):

    def post(self, request):
        print("hit ajax payment")
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            OAUTH_TOKEN = refresh_token()
        try:
            # request.session["access_token"] = Payment.get_oauth_token()
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            facebook_adset = request.POST.get('facebook_adset')
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_content = request.POST.get('content')
            utm_term = request.POST.get('term')
            discount_code = request.POST.get('discount_code')
            print("discount_code: ", discount_code)
            print("source: ", utm_source)
        except Exception as e:
            print("error error", e)
            logging.debug("Get Post params failed: ", e)

        check = Leads.objects.filter(phone=phone).last()
        if check:
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponse(json.dumps({'record_id': check.CRMID}), content_type='application/json')

        try:
            lead = Leads(
                email=email, name=name, phone=phone,
                membership=membership, lead_source=discount_code,
                utm_source=utm_source, facebook_adset=facebook_adset,
                utm_campaign=utm_campaign,
                utm_content=utm_content,
                utm_term=utm_term
            )
            lead.save()
        except Exception as e:
            logging.exception(e)

        url = "https://www.zohoapis.com/crm/v2/Leads"

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": discount_code,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Content": utm_content,
                "UTM_Term": utm_term
            }
            ]
        }

        try:
            response = requests.post(url, json=data, headers=headers)
            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            lead.CRMID = id
            lead.save()
            return HttpResponse(json.dumps({'record_id' : id}), content_type='application/json')
        except Exception as e:
            logging.exception(e)
            return HttpResponse(json.dumps({'record_id' : ''}), content_type='application/json')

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

class AjaxCheckLead(View):

        def get(self, request):
            phone = request.GET.get('phone', '')
            lead = Leads.objects.filter(phone=phone).last()
            issetsLead = False
            if lead:
                issetsLead = True
            return HttpResponse(json.dumps({'status': issetsLead}), content_type='application/json')


class CheckPayment(View):
        def get(self, request):
            phone = request.GET.get('phone', '')
            can_payment = True

            check = Leads.objects.filter(phone=phone).last()
            if check:
                now = timezone.now()
                time_check = now.replace(tzinfo=None) - check.created
                if time_check.total_seconds() / 60 < 840:
                    can_payment = False

            return HttpResponse(json.dumps({'can_payment': can_payment}), content_type='application/json')


class NewPaymentEvent(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        updateTempLeadId(record_id, headers, date)

        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD'%(membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                            '<name>'+name+'</name>' \
                            '<phone>'+phone+'</phone>' \
                            '<address></address>' \
                            '<email>'+email+'</email>' \
                        '</customer>'

        xml_order = '<shops>' \
                        '<shop>' \
                            '<username>'+settings.PAYOO_USERNAME+'</username>' \
                            '<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
                            '<session>'+session.decode("utf-8") +'</session>' \
                            '<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
                            '<shop_domain>https://elsaspeak.com</shop_domain>' \
                            '<shop_back_url>'+shop_back_url+'</shop_back_url>' \
                            '<order_no>'+str(order_no)+'</order_no>' \
                            '<order_cash_amount>'+amount_order+'</order_cash_amount>' \
                            '<order_ship_date>'+order_ship_date+'</order_ship_date>' \
                            '<order_ship_days>0</order_ship_days>' \
                            '<order_description>'+order_description+'</order_description>' \
                            '<notify_url>'+notify_url+'</notify_url>' \
                            '<validity_time>'+validity_time+'</validity_time>' \
                            + customer_info +\
                        '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_content = request.POST.get('content')
            utm_term = request.POST.get('term')
        except Exception as e:
            logging.exception(e)


        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone,
                membership=membership, lead_source=lead_source, utm_source=utm_source,
                facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_content=utm_content, utm_term=utm_term
            )
            lead.save()
        except Exception as e:
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Term": utm_term,
                "UTM_Content": utm_content,
                "Account": account,
            }
            ]
        }
        amount_order = '1795000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '659000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'record_id': id,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': discount_code,
                'payoo_checksum': payoo_checksum,
                'order_for_payoo': order_for_payoo,
                'is_mobile': is_mobile
            })
        except Exception as e:
            logging.exception(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'memberships': memberships,
                'lead_source': lead_source,
                'order_for_payoo': order_for_payoo,
                'payoo_checksum': payoo_checksum,
                'discount_code': discount_code,
                'is_mobile': is_mobile
            })


class PaymentNonCOD(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            print("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logging.exception(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        #update database
        if(record_id != None):
            print("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logging.exception(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        updateTempLeadId(record_id, headers, date)

        try:
            url="https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now.html', {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logging.exception(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no, lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD'%(membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                            '<name>'+name+'</name>' \
                            '<phone>'+phone+'</phone>' \
                            '<address></address>' \
                            '<email>'+email+'</email>' \
                        '</customer>'

        xml_order = '<shops>' \
                        '<shop>' \
                            '<username>'+settings.PAYOO_USERNAME+'</username>' \
                            '<shop_id>'+settings.PAYOO_SHOP_ID+'</shop_id>' \
                            '<session>'+session.decode("utf-8") +'</session>' \
                            '<shop_title>'+settings.SHOP_TITLE+'</shop_title>' \
                            '<shop_domain>https://elsaspeak.com</shop_domain>' \
                            '<shop_back_url>'+shop_back_url+'</shop_back_url>' \
                            '<order_no>'+str(order_no)+'</order_no>' \
                            '<order_cash_amount>'+amount_order+'</order_cash_amount>' \
                            '<order_ship_date>'+order_ship_date+'</order_ship_date>' \
                            '<order_ship_days>0</order_ship_days>' \
                            '<order_description>'+order_description+'</order_description>' \
                            '<notify_url>'+notify_url+'</notify_url>' \
                            '<validity_time>'+validity_time+'</validity_time>' \
                            + customer_info +\
                        '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logging.exception(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
        try:
            email = request.POST.get('email')
            membership = request.POST.get('membership')
            name = request.POST.get('name')
            phone = request.POST.get('phone')
            memberships = request.POST.get('memberships')
            lead_source = request.POST.get('lead_source')
            facebook_adset = request.POST.get('facebook_adset')
            discount_code = request.POST.get('discount_code')
            if facebook_adset[:3] == 'FA2':
                account = "VN Account"
            else:
                account = "US Account"
            utm_source = request.POST.get('source')
            utm_campaign = request.POST.get('campaign')
            utm_term = request.POST.get('term')
            utm_content = request.POST.get('content')
        except Exception as e:
            logging.exception(e)

        # check = Leads.objects.filter(phone=phone).last()
        # if check:
        # 	now = timezone.now()
        # 	time_check = now - check.created
        # 	if time_check.total_seconds() / 60 < 840:
        # 		return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone,
                membership=membership, lead_source=lead_source, utm_source=utm_source,
                facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_term=utm_term,utm_content=utm_content
            )
            lead.save()
        except Exception as e:
            logging.exception(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

            # OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
            {
                "Last_Name": name,
                "Phone": phone,
                "Email": email,
                "Lead_Source": lead_source,
                "Package" : membership,
                "FB_AD_SET": facebook_adset,
                "UTM_Source": utm_source,
                "UTM_Campaign": utm_campaign,
                "UTM_Term": utm_term,
                "UTM_Content": utm_content,
                "Account": account,
            }
            ]
        }
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '865000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            #update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'type': 'LEAD',
                'phone': phone,
                'record_id': id,
                'memberships': memberships,
                'lead_source': lead_source,
                'discount_code': discount_code,
                'payoo_checksum': payoo_checksum,
                'order_for_payoo': order_for_payoo,
                'is_mobile': is_mobile
            })
        except Exception as e:
            logging.exception(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod.html',
            {
                'paypal_ID' : paypal_ID,
                'membership': membership,
                'name': name,
                'email': email,
                'phone': phone,
                'type': 'LEAD',
                'memberships': memberships,
                'lead_source': lead_source,
                'order_for_payoo': order_for_payoo,
                'payoo_checksum': payoo_checksum,
                'discount_code': discount_code,
                'is_mobile': is_mobile
            })