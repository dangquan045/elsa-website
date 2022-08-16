import json
import logging
import random
from datetime import date, timedelta

import requests
import base64


from api.models import LCProvinceModel, LCDistrictModel, LCWardModel, get_model
from elsawebsite import utils
from django.views import View
from django.shortcuts import render
from django.http import HttpResponse
from django.utils import translation
from django.conf import settings

from elsawebsite.payment.base import BaseVoucherPayment
from elsawebsite.utils import email as Email, payment_portal
from django.utils.translation import ugettext_lazy

logger = logging.getLogger(__name__)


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
    country = 'VN'
    lang = 'vi'
    _template = 'pages/covid19-thankyou.html'
    prefix = 'COVID'
    model = get_model(prefix.lower())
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
            'country': self.country,
            'lang': self.lang
        }
    def set_lang(self, request, lang=''):
        translation.activate(lang)
        request.session[translation.LANGUAGE_SESSION_KEY] = lang
        request.LANGUAGE_CODE = lang

    def get(self, request):
        self.set_lang(request, self.lang)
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

FREE_VOUCHER_EMAIL_CONTENT_TH = """
เรียน {name}

ขอบคุณที่เรียนรู้กับเรา กรุณากดลิงก์ด้านล่างเพื่อรับ free voucher:

{link}

---
Let's #Keeplearning together
"""

FREE_VOUCHER_EMAIL_CONTENT_JA = """
{name} さん、

ELSAと一緒に英会話の勉強をすることを心より嬉しく思います。下記のリンクをクリックして、無料クーポンを取得してください。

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
    _template = 'pages/covid19-thankyou.html'
    prefix = 'COVALLV'
    email_template = FREE_VOUCHER_EMAIL_CONTENT_VN
    country = 'VN'
    lang = 'vi'
    url_path = '/covid19-vnforall'
    use_phone = True
    model = get_model(prefix.lower())
    personal_phone = 'đã đăng ký'
    phone_verify_template = 'pages/covid19_sms.html'
    verify_by = 'phone'

    def set_lang(self, request, lang=''):
        translation.activate(lang)
        request.session[translation.LANGUAGE_SESSION_KEY] = lang
        request.LANGUAGE_CODE = lang

    def get_template(self, customer_country):
        if customer_country == 'vn':
            page_template = 'pages/payment/new-vn.html'
        elif customer_country == 'jp':
            page_template = 'pages/payment/new-jp.html'
        elif customer_country == 'th':
            page_template = 'pages/payment/new-th.html'
        else:
            page_template = 'pages/payment/new-en.html'
        return page_template

    def phone_verification(self, request, context):
        return render(request, self.phone_verify_template, context)

    def format_phone(self, phone):
        return phone

    def send_sms(self, phone, sms_code):
        return utils.SMS.send_sms(self.format_phone(phone), f'{sms_code}')

    def valid(self, code):
        try:
            _ = json.loads(self.base64_decode(code))
            assert _['date'] > str(date.today() - timedelta(days=10))
            assert _['signature'] == payment_portal.PayPalTweak.sign('{code}_{email}_{phone}_{name}_{membership}_{date}'.format(**_))
            return _
        except:
            logger.warning(f'LandingCovid19GlobalView: invalid code = {code}')
        return {}

    def passed_verification(self, request, info):
        voucher = self.model.get_voucher(info[self.verify_by], verify=self.verify_by)  # get voucher by phone
        if voucher:  # this phone/email already get voucher and now they use that phone/email again on another submit
            info['vouchers'] = [voucher]
        else:
            info['vouchers'] = BaseVoucherPayment().free_voucher(prefix=self.prefix)
            self.model.save_voucher_o(info['code'], info['vouchers'][0])

        return render(request, self.get_template(self.country.lower()),
                      {"voucher_list": info['vouchers'],
                       "customer_email": info['email'], 'name': info['name'], 'discount_code': self.prefix,
                       'method': 'Email'})

    def get(self, request):
        self.set_lang(request, self.lang)
        code = request.GET.get('code')
        sms_number = request.GET.get('sms_number')
        signature = request.GET.get('signature')
        if code and sms_number and signature:
            logger.info(f'LandingCovid19GlobalView: sms_number {sms_number}')
            _ = self.valid(code)
            if _:
                if signature == payment_portal.PayPalTweak.sign(f"{sms_number.replace(' ', '')}_{_['phone']}"):
                    return self.passed_verification(request, _)
                else:
                    logger.warning(f"LandingCovid19GlobalView: Fake code {sms_number}; ip {request.META.get('REMOTE_ADDR')}")
                    return self.phone_verification(request, {'signature': signature, 'code': code,
                                                             'phone': _['phone'],
                                                             'error': str(ugettext_lazy('Wrong number! Please try again!'))}, )
        elif code:
            _ = self.valid(code)
            if _:
                voucher = self.model.get_voucher(_['code'])  # get voucher by sms_code
                if voucher:  # this happens when user re-click after they got voucher with that link before
                    _['vouchers'] = [voucher]
                    return self.passed_verification(request, _)
                else:  # they have't got the voucher
                    if self.verify_by == 'phone':  # need to verify their number
                        sms_number = self.model.get_phone_sms_number(_['phone'])  # one number be sent sms only one time
                        if not sms_number:
                            sms_number = random.randint(10000, 100000)
                            try:
                                self.send_sms(_['phone'], f"ELSA verification number {sms_number}")
                            except:
                                logger.exception('send sms error')
                                # TODO: sorry template
                                return render(request, self._template, self.normal_view_context())
                            self.model.save_sms_number(_['code'], sms_number)
                        _['sms_number'] = sms_number
                        signature = payment_portal.PayPalTweak.sign(f"{_['sms_number']}_{_['phone']}")
                        return self.phone_verification(request, {'signature': signature, 'code': code,
                                                                 'phone': _['phone']},)
                    else:  # no need to verify their number
                        return self.passed_verification(request, _)
            else:
                logger.warning(f'LandingCovid19GlobalView: Fake code {request.META.get("REMOTE_ADDR")}')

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
                {'messages': str(ugettext_lazy("Lack of information")), 'error': True}),
                content_type='application/json', status=400)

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
                    {'messages': str(ugettext_lazy("Please confirm you are not a robot")), 'error': True}),
                    content_type='application/json', status=400)

        _ = self.form_check(data)
        if _:
            return _

        if not self.save_image:
            data['image'] = ''

        try:
            _ = self.model.new(data, verify_by=self.verify_by, prefix=self.prefix.lower())
            code = self.generate_link(_.sms_code, data['email'], data['phone'], data['name'])
            link = f'https://elsaspeak.com{self.url_path}?code={code}'
            content = self.get_email_content(data['name'], link)
            Email.send_mail_async(data['email'], 'Free voucher for all', content)
            instruction = str(ugettext_lazy('Thank you for submission. Please check your email and follow instruction to get free voucher'))
            if self.use_phone and self.country == 'VN':
                instruction += f'. Nhắn tin theo cú pháp <strong>ELSA {_.sms_code}</strong> gửi đến 8100 bằng ' \
                               f'số điện thoại {self.personal_phone} để nhận mã kích hoạt vào email/tin nhắn (1500đ/ tin nhắn)',
            return HttpResponse(json.dumps({
                'messages': str(instruction),
                'error': False
            }), content_type='application/json', status=200)
        except ValueError as e:
            logger.info(f'LandingCovid19View {str(e)} {data}')
            if str(e) == f'Invalid: {self.verify_by} is used':
                if self.verify_by == 'email':
                    messages = ugettext_lazy('This email already got a voucher. You can not get more with it. Thanks!')
                else:
                    messages = ugettext_lazy('This phone already got a voucher. You can not get more with it. Thanks!')
            else:
                if self.verify_by == 'email':
                    messages = ugettext_lazy('Your email is invalid!')
                else:
                    messages = ugettext_lazy('Your phone is invalid!')
            return HttpResponse(json.dumps({
                'messages': str(messages),
                'error': True
            }), content_type='application/json', status=400)
        except:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': str(ugettext_lazy('Server Error')),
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

    def generate_link(self, code, email, phone, name, membership='three_months_credit'):
        today = str(date.today())
        signature = payment_portal.PayPalTweak.sign(f'{code}_{email}_{phone}_{name}_{membership}_{today}')
        _ = json.dumps({
            'code': code,
            'email': email,
            'phone': phone,
            'name': name,
            'membership': membership,
            'signature': signature,
            'date': today
        })
        return self.base64_encode(_)

    def post(self, request):
        if self.use_phone:
            return self.post_phone(request)
        else:
            return self.post_email(request)


class LandingCovid19PartnerEDU2View(LandingCovid19AllView):
    prefix = 'COVEDU2'
    model = get_model(prefix.lower())
    url_path = '/covid19-edu2'
    captcha = True
    use_phone = False

    def post(self, request):
        return self.post_email(request)

    def format_phone(self, phone):
        _ = phone
        while _[0] == '0':
            _ = _[1:]
        if len(_) <= 8:
            raise ValueError(f'Invalid phone {phone}')
        if _[0] == '+':
            return _
        elif len(_) < 11:
            return f'+84{_}'
        elif _[:2] == '84':
            return f'+{_}'
        raise ValueError(f'Invalid phone {phone}')


class LandingCovid19GlobalView(LandingCovid19AllView):
    # TODO: captcha for sms form
    captcha = True
    _template = 'pages/covid19-thankyou.html'
    lang = 'en'
    teach_google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSdDs5fJbd81fdRFIuP95R94uCZnyXfSL2CG5Hmma03LOUxJ-g/viewform'
    google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSc-XT5Mw5jc8CRuWif2nXigYDKN6Ckpz7MbUwFUokcSLDOLWw/viewform'
    url_path = '/covid19'
    country = ''
    prefix = 'KEEPLEARNALL'
    email_template = FREE_VOUCHER_EMAIL_CONTENT
    extra_logo_header = ''
    extra_logo_link = ''
    extra_logo_footer = ''
    use_phone = False
    automatic = False

    def normal_view_context(self):
        return {
            'teach_google_form': self.teach_google_form,
            'google_form': self.google_form,
            'up_image': self.up_image,
            'captcha': self.captcha,
            'save_image': self.save_image,
            'extra_logo_header': self.extra_logo_header,
            'extra_logo_footer': self.extra_logo_footer,
            'extra_logo_link': self.extra_logo_link,
            'automatic': self.automatic,
            'country': self.country
        }

    def form_check(self, data):
        try:
            name = data['name']
            phone = data['phone']
            email = data['email']
            lead_source = data['lead_source']
            file_up = data.get('image', '')
        except Exception as e:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'invaild data',
                'error': True
            }), content_type='application/json', status=400)

        if (
                not name or not phone or not email or not lead_source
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


class LandingCovid19IndoView(LandingCovid19GlobalView):
    url_path = '/covid19-id'
    lang = 'id'
    google_form = 'https://docs.google.com/forms/d/1Rl68UtXmaAdDXlshh8klGv-7n_BVdrHo6aGda-x5-CY/edit'
    prefix = 'KEEPLEARNIND'


class LandingCovid19ThaiView(LandingCovid19GlobalView):
    # captcha = False
    url_path = '/covid19-th'
    lang = 'th'
    teach_google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSciE7n8DGQXuEwI6w2tXYbO2BDgWRb1IjeQGSbkvsuqfqATBg/viewform'
    google_form = 'https://docs.google.com/forms/d/1XzK0IBeJ1nkpt4oSsZ87sfBfXn0mbl8jwfN-aoVNtbo/edit'
    prefix = 'KEEPLEARNTHAI'
    extra_logo_header = 'assets/third-party/logo/seac.png'
    extra_logo_footer = 'assets/third-party/logo/SEAC logo_RGB_Red.png'
    email_template = FREE_VOUCHER_EMAIL_CONTENT_TH
    extra_logo_link = 'https://www.seasiacenter.com/'
    automatic = True
    country = 'th'


class LandingCovid19JapanView(LandingCovid19GlobalView):
    url_path = '/covid19-ja'
    lang = 'ja'
    # google_form = 'https://docs.google.com/forms/d/1Rl68UtXmaAdDXlshh8klGv-7n_BVdrHo6aGda-x5-CY/edit'
    prefix = 'KEEPLEARNJPN'
    email_template = FREE_VOUCHER_EMAIL_CONTENT_JA
    automatic = True
    country = 'jp'
