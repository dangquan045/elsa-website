import datetime
import json
import logging
import requests
import urllib
import hashlib
import uuid
import base64
import re
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect)
from django.utils import timezone
from django.conf import settings
from zohoelsa.models import Leads
from elsawebsite.utils import (
    get_token
)
from helper import profile as pf


class TestLog:
    def info(self, msg):
        print(msg)


logger = logging.getLogger('logdna')
log_cookie_all_view_function = pf.create_log_cookie_decorator_for_class(logger=logger,
                                                                        pre_message='Visiting cookie log on pre-payment view',
                                                                        pos_message='Useful for tracking user')


@log_cookie_all_view_function
class NewPayment(View):
    get_template = 'vn/pay_now_payment_GET.html'
    post_template = 'vn/pay_now_payment_POST.html'

    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            logger.info("REQUEST ACCESS TOKEN RESPONSE: ", json.loads(response.text))
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
            logger.info("OAUTH_TOKEN: %s" % OAUTH_TOKEN)
        except Exception as e:
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
            logger.error("Failed to get OAUTH_TOKEN. Getting token from session. Error: %s. OAUTH_TOKEN: %s" % (
                e, OAUTH_TOKEN))

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')
        logger.info("Record_id: {}, Street: {}, data: {}, payment_method: {}".format(
            record_id, street, date, payment_method))
        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error("Failed saving lead: %s" % error)

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            logger.info("Zoho update info. Url: {}. Data: {}. headers: {}. response.text: {}".format(
                url, data, headers, response.text))
            return render(request, self.get_template, {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error("Failed updating zoho: %s" % e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
                    '</shop>' \
                    '</shops>'
        return xml_order

    def isMobile(self, request):
        MOBILE_AGENT_RE = re.compile(r".*(iphone|mobile|androidtouch)", re.IGNORECASE)

        if MOBILE_AGENT_RE.match(request.META['HTTP_USER_AGENT']):
            return True
        else:
            return False

    def get_amount(self, membership):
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
        return order_description, amount_order

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
            logger.info("OAUTH_TOKEN: %s" % OAUTH_TOKEN)
        except Exception as e:
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]
            logger.error("Failed to get OAUTH_TOKEN. Getting token from session. Error: %s. OAUTH_TOKEN: %s" % (
                e, OAUTH_TOKEN))

        email = request.POST.get('email', '')
        membership = request.POST.get('membership', '')
        name = request.POST.get('name', '')
        phone = request.POST.get('phone', '')
        memberships = request.POST.get('memberships', '')
        lead_source = request.POST.get('lead_source', '')
        facebook_adset = request.POST.get('facebook_adset', '')
        discount_code = request.POST.get('discount_code', 'TELVI')
        gclid_field = request.POST.get('gclid_field', '')

        utm_source = request.POST.get('source', '')
        utm_campaign = request.POST.get('campaign', '')

        utm_content = request.POST.get('content', '')
        utm_term = request.POST.get('term', '')
        try:
            # if len(facebook_adset) < 3:
            # 	account = ''
            # elif facebook_adset[:3] == 'FA_':
            # 	account = "US Account"
            # else:
            # 	account = "VN Account"
            logger.info(
                "email: {} membership: {} name: {} phone: {} memberships: {} lead_source: {} facebook_adset: {} discount_code: {} gclid_field: {} utm_source: {} utm_campaign: {} utm_content: {} utm_term: {}".format(
                    email, memberships, name, phone, memberships,
                    lead_source, facebook_adset, discount_code, gclid_field, utm_source, utm_campaign, utm_content,
                    utm_term
                ))
        except Exception as e:
            logger.error("Failed to log: %s" % e)

        check = Leads.objects.filter(phone=phone).last()
        logger.info("Leads.objects.filter(phone=phone).last(): %s" % check)
        if check and lead_source != 'AT':
            now = timezone.now()
            time_check = now.replace(tzinfo=None) - check.created
            if time_check.total_seconds() / 60 < 840:
                return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(
                email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign,
                utm_content=utm_content, utm_term=utm_term
            )
            lead.save()
            logger.info("Sync lead to database %s" % lead)
        except Exception as e:
            logger.error("Failed to save lead: %s" % e)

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
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
                    "UTM_Content": utm_content,
                    "UTM_Term": utm_term,
                    "GCLID_Field": gclid_field,
                }
            ]
        }
        order_description, amount_order = self.get_amount(membership)
        is_mobile = False

        if self.isMobile(request):
            is_mobile = True
        try:
            response = requests.post(url, json=data, headers=headers)
            logger.info("Sync lead to ZohoCRM. URL: {} Data: {} headers: {} response.text: {}".format(
                url, data, headers, response.text))

            json_data = json.loads(response.text)["data"][0]
            logger.info('json_data from Zoho CRM %s' % json_data)
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            logger.info('Update CRM ID to database')
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()

            return render(request, self.post_template,
                          {
                              'paypal_ID': paypal_ID,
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
                              'is_mobile': is_mobile,
                              'price': int(amount_order)
                          })
        except Exception as e:
            logger.error("Error when sync lead to ZohoCRM: %s" % e)
            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, self.post_template,
                          {
                              'paypal_ID': paypal_ID,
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
                              'is_mobile': is_mobile,
                              'price': int(amount_order)
                          })


@log_cookie_all_view_function
class NewPaymentCOD(NewPayment):
    get_template = 'vn/pay_now_payment_GET.html'
    post_template = 'vn/pay_now_no_online_payment_POST.html'

    def get_amount(self, membership):
        amount_order = '1965000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak Không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '537000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order


@log_cookie_all_view_function
class PaymentInstapage(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s_LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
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
            logger.error(e)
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
        except Exception as e:
            tracking_instapage = 15002536
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
            logger.info("Sync lead from payment via Instapage to database")
        except Exception as e:
            logger.error("Error when lead to database")
            logger.error(e)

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
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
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
            # sync lead to CRM
            response = requests.post(url, json=data, headers=headers)
            logger.info("Sync lead from payment via Instapage to ZohoCRM")
            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            logger.info("Update CRM ID from payment via Instapage to database")
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()

            return render(request, 'vn/pay_now_instapage_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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
            logger.error("Error when sync lead from payment via Instapage to ZohoCRM")
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_instapage_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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


@log_cookie_all_view_function
class Payment(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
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

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        if payment_method == 'CODPayment':
            payment_method = 'COD'
        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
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
            return render(request, 'vn/thank_pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    def post(self, request):

        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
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
        except Exception as e:
            logger.error(e)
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
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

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
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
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
            # update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/thank_pay_now_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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
            logger.error(e)
            return render(request, 'vn/thank_pay_now_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })


@log_cookie_all_view_function
class PaymentNew(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_new_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    def post(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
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
        except Exception as e:
            tracking_instapage = 15002536
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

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
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
                    "Account": account,
                }
            ]
        }

        try:
            response = requests.post(url, json=data, headers=headers)

            json_data = json.loads(response.text)["data"][0]
            id = json_data['details']['id']
            # update CRM ID
            lead.CRMID = id
            lead.save()
            return render(request, 'vn/pay_now_new_payment_POST.html',
                          {
                              'tracking_instapage': tracking_instapage,
                              'paypal_ID': paypal_ID,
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
            logger.error(e)
            return render(request, 'vn/pay_now_new_payment_POST.html',
                          {
                              'tracking_instapage': tracking_instapage,
                              'paypal_ID': paypal_ID,
                              'membership': membership,
                              'name': name,
                              'email': email,
                              'phone': phone,
                              'memberships': memberships,
                              'lead_source': lead_source,
                              'discount_code': lead_source
                          })


@log_cookie_all_view_function
class NewPaymentEvent(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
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
            logger.error(e)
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
        except Exception as e:
            logger.error(e)

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

        paypal_ID = '2PJCQ3AV6RLFA'
        url = "https://www.zohoapis.com/crm/v2/Leads"

        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}
        data = {
            "data": [
                {
                    "Last_Name": name,
                    "Phone": phone,
                    "Email": email,
                    "Lead_Source": lead_source,
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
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
            # update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_event_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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


@log_cookie_all_view_function
class PaymentNonCOD(View):
    @classmethod
    def get_oauth_token(self):
        CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
        CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
        REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
              "&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
        try:
            response = requests.post(URL)
            ACCESS_TOKEN = json.loads(response.text)["access_token"]
            return ACCESS_TOKEN
        except Exception as e:
            logger.error(e)
            return ""

    def get(self, request):
        try:
            OAUTH_TOKEN = get_token()
        except Exception as e:
            logger.error(e)
            request.session["access_token"] = self.get_oauth_token()
            OAUTH_TOKEN = request.session["access_token"]

        record_id = request.GET.get('record_id')
        street = request.GET.get('Street')
        date = request.GET.get('date')
        payment_method = request.GET.get('payment_method')

        # update database
        if (record_id != None):
            logger.info("record id: ", record_id)
            try:
                lead = Leads.objects.get(CRMID=record_id)
                lead.address = street
                lead.save()
                logger.info('Payment NonCod Lead saved successfully: %s' % lead)
            except Exception as e:
                logger.error(e)

        # REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
        # try:
        # 	OAUTH_TOKEN = request.session["access_token"]
        # except:
        # 	OAUTH_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"
        headers = {"Authorization": "Zoho-oauthtoken " + OAUTH_TOKEN}

        try:
            url = "https://www.zohoapis.com/crm/v2/Leads/" + record_id
            data = {
                "data": [{
                    "Street": street,
                    "Description": date,
                    "GCLID": "CMPjuu-Xx78CFRSTjgodPHsA3Q",
                }],
                "wf_trigger": "true"
            }
            response = requests.put(url, json=data, headers=headers)
            return render(request, 'vn/pay_now_payment_GET.html',
                          {"submitted_msg": "Done", "payment_method": payment_method})
        except Exception as e:
            logger.error(e)
            return redirect('vn')

    @classmethod
    def genarate_payoo_order(self, amount_order, order_description, membership, name, phone, email, order_no,
                             lead_source):

        order_description = urllib.parse.quote(order_description)
        shop_back_url = urllib.parse.quote('http://elsaspeak.com/new-payment/thank-you/payoo')
        notify_url = urllib.parse.quote('https://elsaspeak.com/notify_payoo')
        today = timezone.now()
        next_day = today + datetime.timedelta(days=2)
        order_ship_date = today.strftime('%d/%m/%Y')
        validity_time = next_day.strftime('%Y%m%d%H%M%S')
        session = '%s__%s__%s__%s__LEAD' % (membership, phone, email, lead_source)

        session = base64.b64encode(session.encode('utf-8'))

        customer_info = '<customer>' \
                        '<name>' + name + '</name>' \
                                          '<phone>' + phone + '</phone>' \
                                                              '<address></address>' \
                                                              '<email>' + email + '</email>' \
                                                                                  '</customer>'

        xml_order = '<shops>' \
                    '<shop>' \
                    '<username>' + settings.PAYOO_USERNAME + '</username>' \
                                                             '<shop_id>' + settings.PAYOO_SHOP_ID + '</shop_id>' \
                                                                                                    '<session>' + session.decode(
            "utf-8") + '</session>' \
                       '<shop_title>' + settings.SHOP_TITLE + '</shop_title>' \
                                                              '<shop_domain>https://elsaspeak.com</shop_domain>' \
                                                              '<shop_back_url>' + shop_back_url + '</shop_back_url>' \
                                                                                                  '<order_no>' + str(
            order_no) + '</order_no>' \
                        '<order_cash_amount>' + amount_order + '</order_cash_amount>' \
                                                               '<order_ship_date>' + order_ship_date + '</order_ship_date>' \
                                                                                                       '<order_ship_days>0</order_ship_days>' \
                                                                                                       '<order_description>' + order_description + '</order_description>' \
                                                                                                                                                   '<notify_url>' + notify_url + '</notify_url>' \
                                                                                                                                                                                 '<validity_time>' + validity_time + '</validity_time>' \
                    + customer_info + \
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
            logger.error(e)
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
        except Exception as e:
            logger.error(e)

        # check = Leads.objects.filter(phone=phone).last()
        # if check:
        # 	now = timezone.now()
        # 	time_check = now - check.created
        # 	if time_check.total_seconds() / 60 < 840:
        # 		return HttpResponseRedirect(request.META.get('HTTP_REFERER', '/'))

        # save lead to database
        try:
            lead = Leads(email=email, name=name, phone=phone, membership=membership, lead_source=lead_source,
                         utm_source=utm_source, facebook_adset=facebook_adset, utm_campaign=utm_campaign)
            lead.save()
        except Exception as e:
            logger.error(e)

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
                    "Package": membership,
                    "FB_AD_SET": facebook_adset,
                    "UTM_Source": utm_source,
                    "UTM_Campaign": utm_campaign,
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
            # update CRM ID
            lead.CRMID = id
            lead.save()
            order_for_payoo = self.genarate_payoo_order(
                amount_order, order_description, membership, name, phone, email, id, discount_code)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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
            logger.error(e)

            order_for_payoo = self.genarate_payoo_order(amount_order, order_description, membership, name, phone, email,
                                                        uuid.uuid4(), lead_source)

            payoo_key = settings.PAYOO_KEY.encode()

            payoo_checksum = hashlib.sha512(payoo_key + order_for_payoo.encode()).hexdigest()
            return render(request, 'vn/pay_now_non_cod_payment_POST.html',
                          {
                              'paypal_ID': paypal_ID,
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
