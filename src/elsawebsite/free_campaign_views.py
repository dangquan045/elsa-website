import json
import logging
import requests
import base64


from api.models import LCProvinceModel, LCDistrictModel, LCWardModel, FreeVouchers
from elsawebsite import utils
from elsawebsite.baseviews import BasePaymentView
from django.views import View
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import translation
from django.conf import settings
from elsawebsite.utils import email, payment_portal

logger = logging.getLogger('logdna')


VN_LIST_PROVINCE = []
VN_LIST_DISTRICT = []
VN_LIST_WARD = []
for i, province in enumerate(LCProvinceModel.objects.filter(country_code='VN')):
    VN_LIST_PROVINCE.append({
        'id': province.id,
        'text': province.province_name
    })
    if i == 0:
        for j, district in enumerate(LCDistrictModel.objects.filter(country_code='VN', province_id=province.id)):
            VN_LIST_DISTRICT.append({
                'id': district.id,
                'text': district.district_name
            })
            if j == 0:
                for ward in LCWardModel.objects.filter(
                                                        country_code='VN',
                                                        province_id=province.id,
                                                        district_id=district.id
                                                    ):
                    VN_LIST_WARD.append({
                        'id': ward.id,
                        'text': ward.commune_name
                    })


class LandingCovid19View(View):
    up_image = True
    save_image = False
    captcha = True
    captcha_server = False
    _model = ''
    _template = 'pages/covid19.html'
    prefix = 'COVID'
    model = FreeVouchers[prefix.lower()]
    url_path = '/covid19-vn'
    personal_phone = 'phụ huynh'

    def normal_view_context(self):
        return {
            'up_image': self.up_image,
            'captcha': self.captcha,
            'save_image': self.save_image,
            'VN_LIST_PROVINCE': VN_LIST_PROVINCE,
            'VN_LIST_DISTRICT': VN_LIST_DISTRICT,
            'VN_LIST_WARD': VN_LIST_WARD,
            'url_path': self.url_path,
        }

    def get(self, request):
        return render(request, self._template, self.normal_view_context())

    def form_check(self, data):
        try:
            name_parent = data['name']
            phone_parent = data['phone']
            address = data['address']
            email_parent = data['email']
            name_child = data['name_child']
            dob_child = data['dob_child']
            school_child = data['school_child']
            level_child = data['level_child']
            file_up = data['image']
            if (
                    not name_parent or not phone_parent or not address
                    or not email_parent or not name_child or not dob_child or not school_child or not level_child
                    or (self.save_image and not file_up)
            ):
                return HttpResponse(json.dumps({
                    'messages': 'Thông tin không đầy đủ. Hãy điền tất cả các trường có dấu * (bắt buộc)',
                    'error': True
                }), content_type='application/json', status=400)
            if self.up_image and self.save_image:
                try:
                    base64.b64decode(file_up)
                except:
                    return HttpResponse(json.dumps({
                        'messages': 'Invalid Image',
                        'error': True
                    }), content_type='application/json', status=400)
        except Exception as e:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'invaild',
                'error': True
            }), content_type='application/json', status=400)

        return False

    def post_phone(self, request):
        try:
            data = json.loads(request.body)
        except Exception as e:
            logger.warning(f"LandingCovid19View: can't decode body, use POST {request.POST.dict()}")
            data = request.POST.dict()

        if not data:
            logger.warning('LandingCovid19View :: No data found')
            return HttpResponse(json.dumps(
                {'messages': "Thiếu thông tin", 'error': True}), content_type='application/json', status=400)

        # get google captcha
        if self.captcha and self.captcha_server:
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': data.get('g-recaptcha-response', None),
                'remoteip': request.META.get("REMOTE_ADDR", None),
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            if not result:
                return HttpResponse(json.dumps(
                    {'messages': "Hãy xác nhận bạn không phải robot", 'error': True}), content_type='application/json', status=400)

        _ = self.form_check(data)
        if _:
            return _
        if not self.save_image:
            data['image'] = ''

        try:
            _ = self.model.new(data, verify_by='phone', prefix=self.prefix.lower())
            return HttpResponse(json.dumps({
                'messages': f'Nhắn tin theo cú pháp <strong>ELSA {_.sms_code}</strong> gửi đến 8100 bằng '
                            f'số điện thoại {self.personal_phone} để nhận mã kích hoạt vào email/tin nhắn (1500đ/ tin nhắn)',
                'error': False
            }), content_type='application/json', status=200)
        except ValueError as e:
            if str(e) == 'Invalid: phone is used':
                messages = 'Số điện thoại đã nhận được mã kích hoạt, không thể nhận thêm. Cảm ơn bạn!'
            else:
                # messages = 'Số điện thoại hoặc ảnh không đúng!'
                messages = 'Số điện thoại không đúng!'
            return HttpResponse(json.dumps({
                'messages': messages,
                'error': True
            }), content_type='application/json', status=400)
        except:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'Server Error',
                'error': True
            }), content_type='application/json', status=400)

    def post(self, request):
        return self.post_phone(request)


FREE_VOUCHER_EMAIL_CONTENT_VN = """
Thân gửi {name}

Chân thành cảm ơn bạn đã đăng kí tham dự chương trình ELSA PRO SUPPORT COVID. Dưới đây là link để bạn xem mã kích hoạt và hướng dẫn.

{link}

---
Let's #Keeplearning together
"""


FREE_VOUCHER_EMAIL_CONTENT = """
Dear {name}

Thank you for being with us. Please follow below link to get your free voucher:

{link}

---
Let's #Keeplearning together
"""


class LandingCovid19AllView(LandingCovid19View):
    up_image = False
    save_image = False
    captcha = True
    captcha_server = False
    _model = ''
    _template = 'pages/covid19_vn.html'
    prefix = 'COVALLV'
    email_template = FREE_VOUCHER_EMAIL_CONTENT_VN
    country = 'VN'
    lang = 'vi'
    url_path = '/covid19-vnforall'
    use_phone = True
    model = FreeVouchers[prefix.lower()]
    personal_phone = 'đã đăng ký'
    phone_verify_template = 'pages/covid19_sms.html'

    def set_lang(self, request, lang=''):
        translation.activate(lang)
        request.session[translation.LANGUAGE_SESSION_KEY] = lang
        request.LANGUAGE_CODE = lang

    def valid(self, code):
        try:
            _ = json.loads(self.base64_decode(code))
            assert _['signature'] == payment_portal.PayPalTweak.sign('{code}_{email}_{name}_{membership}'.format(**_))
            voucher = self.model.get_email_voucher(_['email'])
            if voucher:
                _['vouchers'] = [voucher]
            else:
                _['vouchers'] = BasePaymentView.free_voucher()
                self.model.save_voucher_o(_['code'], _['vouchers'][0])
            return _
        except:
            logger.warning(f'LandingCovid19GlobalView: code = {code}')
        return {}

    def get_template(self, customer_country):
        if customer_country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif customer_country == 'JP':
            page_template = 'pages/paypal-jp.html'
        elif customer_country == 'TH':
            page_template = 'pages/paypal-th.html'
        else:
            page_template = 'pages/payment/new-en.html'
        return page_template

    def email_verification(self, request, info):
        return render(request, self.get_template(self.country),
                      {"voucher_list": info['vouchers'],
                       "customer_email": info['email'], 'name': info['name'], 'discount_code': self.prefix,
                       'method': 'Email'})

    def phone_verification(self, request):
        return render(request, self.phone_verify_template)

    def send_sms(self, phone, sms_code):
        utils.SMS.send_sms(phone, f'Hello, this is ELSA, here is your activation code: {sms_code}')

    def get(self, request):
        self.set_lang(request, self.lang)
        code = request.GET.get('code')
        sms_code = request.GET.get('sms_code')
        if code and not sms_code:
            _ = self.valid(code)
            if _:
                self.send_sms(_['phone'], f"{_['code'][:5]}")
                return self.phone_verification(request)
            else:
                logger.warning('LandingCovid19GlobalView: Fake code {request.META.get("REMOTE_ADDR")}')
        elif code:
            _ = self.valid(code)
            if _:
                if _['code'][:5] == sms_code:
                    return self.email_verification(request, _)
        return render(request, self._template, self.normal_view_context())

    def form_check(self, data):
        try:
            name_parent = data['name']
            phone_parent = data['phone']
            address = data['address']
            email_parent = data['email']
            cmnd = data['cmnd']
            dob = data['dob']
            job = data['job']
            device = data['device']
            lead_source = data['lead_source']
            file_up = data.get('image', '')
        except Exception as e:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'invaild',
                'error': True
            }), content_type='application/json', status=400)

        if (
                not name_parent or not phone_parent or not address
                or not email_parent or not lead_source or not device or not job
                or (self.save_image and not file_up)
        ):
            return HttpResponse(json.dumps({
                'messages': 'Lack of information. Please fill all fields with * (Required)',
                'error': True
            }), content_type='application/json', status=400)
        if self.up_image and self.save_image:
            try:
                base64.b64decode(file_up)
            except:
                return HttpResponse(json.dumps({
                    'messages': 'Invalid Image',
                    'error': True
                }), content_type='application/json', status=400)

        return False

    def post_email(self, request):
        try:
            data = json.loads(request.body)
        except Exception as e:
            logger.warning(f"LandingCovid19View: can't decode body, use POST {request.POST.dict()}")
            data = request.POST.dict()

        if not data:
            logger.warning('LandingCovid19View :: No data found')
            return HttpResponse(json.dumps(
                {'messages': "Lack of infomation", 'error': True}), content_type='application/json', status=400)

        # get google captcha
        if self.captcha and self.captcha_server:
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': data.get('g-recaptcha-response', None),
                'remoteip': request.META.get("REMOTE_ADDR", None),
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            if not result:
                return HttpResponse(json.dumps(
                    {'messages': "Please confirm you are not a robot", 'error': True}), content_type='application/json', status=400)

        _ = self.form_check(data)
        if _:
            return _

        if not self.save_image:
            data['image'] = ''

        try:
            _ = self.model.new(data, verify_by='email', prefix=self.prefix.lower())
            code = self.generate_link(_.sms_code, data['email'], data['name'])
            link = f'https://elsaspeak.com{self.url_path}?code={code}'
            content = self.get_email_content(data['name'], link)
            email.send_mail_async(data['email'], 'Free voucher for K-12 student', content)
            return HttpResponse(json.dumps({
                'messages': f'Thank you for submission. Please check your email and follow instruction to get your voucher',
                'error': False
            }), content_type='application/json', status=200)
        except ValueError as e:
            if str(e) == 'Invalid: email is used':
                messages = 'This email already got a voucher. You can not get more with it. Thanks!'
            else:
                messages = 'Your email is invalid!'
            return HttpResponse(json.dumps({
                'messages': messages,
                'error': True
            }), content_type='application/json', status=400)
        except:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'Server Error',
                'error': True
            }), content_type='application/json', status=400)

    def get_email_content(self, name, link):
        return self.email_template.format(name=name, link=link)

    @staticmethod
    def base64_encode(_):
        return base64.b64encode(_.encode('utf-8')).decode("utf-8")

    @staticmethod
    def base64_decode(_):
        return base64.b64decode(_.encode('utf-8')).decode('utf-8')

    def generate_link(self, code, email, name, membership='three_months_credit'):
        signature = payment_portal.PayPalTweak.sign(f'{code}_{email}_{name}_{membership}')
        _ = json.dumps({
            'code': code,
            'email': email,
            'name': name,
            'membership': membership,
            'signature': signature
        })
        return self.base64_encode(_)

    def post(self, request):
        if self.use_phone:
            return self.post_phone(request)
        else:
            return self.post_email(request)


class LandingCovid19GlobalView(LandingCovid19AllView):
    _template = 'pages/covid19-global.html'
    lang = 'en'
    teach_google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSdDs5fJbd81fdRFIuP95R94uCZnyXfSL2CG5Hmma03LOUxJ-g/viewform'
    google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSc-XT5Mw5jc8CRuWif2nXigYDKN6Ckpz7MbUwFUokcSLDOLWw/viewform'
    url_path = '/covit19'
    country = ''
    prefix = 'KEEPLEARNALL'
    email_template = FREE_VOUCHER_EMAIL_CONTENT
    extra_logo = ''

    def normal_view_context(self):
        return {
            'teach_google_form': self.teach_google_form,
            'google_form': self.google_form,
            'up_image': self.up_image,
            'captcha': self.captcha,
            'save_image': self.save_image,
            'extra_logo': self.extra_logo
        }


class LandingCovid19IndoView(LandingCovid19GlobalView):
    url_path = '/covit19-id'
    lang = 'id'
    google_form = 'https://docs.google.com/forms/d/1Rl68UtXmaAdDXlshh8klGv-7n_BVdrHo6aGda-x5-CY/edit'
    prefix = 'KEEPLEARNIND'


class LandingCovid19ThaiView(LandingCovid19GlobalView):
    url_path = '/covit19-th'
    lang = 'th'
    teach_google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSciE7n8DGQXuEwI6w2tXYbO2BDgWRb1IjeQGSbkvsuqfqATBg/viewform'
    google_form = 'https://docs.google.com/forms/d/1XzK0IBeJ1nkpt4oSsZ87sfBfXn0mbl8jwfN-aoVNtbo/edit'
    prefix = 'KEEPLEARNTHAI'
    extra_logo = 'assets/third-party/logo/seac.png'


class LandingCovid19JapanView(LandingCovid19GlobalView):
    url_path = '/covit19-ja'
    lang = 'ja'
    # google_form = 'https://docs.google.com/forms/d/1Rl68UtXmaAdDXlshh8klGv-7n_BVdrHo6aGda-x5-CY/edit'
    prefix = 'KEEPLEARNJPN'
