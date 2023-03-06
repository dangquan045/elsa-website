import json
import logging

import requests
from django.conf import settings
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View

from api.models_youth import YouthUnionStat, Youth, YouthUnionProvince, YouthUnionDistrict, YouthUnionSchool, \
    YouthUnionUniversity
from elsawebsite import utils
from elsawebsite.utils import email
from elsawebsite.utils.notification import backend_notification
from elsawebsite.utils.throttling import real_ip

logger = logging.getLogger(__name__)


province_list = list(YouthUnionProvince.objects.all().values())
province_dict = {item['code']: item['name'] for item in province_list}


class YouthUnionDashboard(View):
    def get(self, request):
        data_province = list(YouthUnionStat.objects.filter(school_or_province='province').order_by('-total')[:10].values())
        data_school = list(YouthUnionStat.objects.filter(school_or_province='school').order_by('-total')[:10].values())
        data_college = list(YouthUnionStat.objects.filter(school_or_province='university').order_by('-total')[:10].values())
        total = YouthUnionStat.objects.filter(school_or_province='province').aggregate(Sum('total'))
        for item in data_school:
            _province_id = item['_id'].split('-')[0]
            item['name'] = f"{item['name']} ({province_dict[_province_id]})"
        data = {
            'data_province': data_province,
            'data_school': data_school,
            'data_college': data_college,
            'total': total,
        }
        return HttpResponse(json.dumps(data),
                            content_type='application/json', status=200)


deep_link = 'https://share.elsanow.io/RmJc3Q3Mm7'


EMAIL_CONTENT_VN = """
Thân gửi {name}

Chân thành cảm ơn bạn đã đăng kí tham dự chương trình YOUTH UNION. Dưới đây là link để bạn mở bài test trên điện thoại.

{link}

---
Let's #Keeplearning together
"""


class YouthRegistrationApi(View):
    captcha = False
    captcha_server = False
    model = Youth

    @staticmethod
    def check_format_phone(phone):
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

    @staticmethod
    def format_phone(phone):
        if phone.startswith('+84'):
            pass
        elif phone.startswith('84'):
            phone = f'+{phone}'
        elif phone.startswith('084'):
            phone = f'+{phone[1:]}'
        elif phone.startswith('0'):
            phone = f'+84{phone[1:]}'
        else:
            phone = f'+84{phone}'
        return phone

    def send_sms(self, phone, sms_code):
        return utils.SMS.send_sms(self.format_phone(phone), f'{sms_code}')

    def login_user(self, email, password, user_ip):
        body = {"email": email, "password": password,
                "finish_onboard": False, "username": email}
        return self._login_user(body, user_ip)

    def login_user_facebook(self, facebook_token, user_ip):
        body = {"facebook_token": facebook_token, "finish_onboard": False}
        return self._login_user(body, user_ip)

    def _login_user(self, body, user_ip):
        logger.info(f'YouthRegistrationApi Login {body}')
        if settings.ENVIRON == 'DEV':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.post(LOGIN_URL, headers=headers, json=body)
        logger.info(f'YouthRegistrationApi Login {response.status_code}{response.text}')
        if response.status_code == 200:
            return response.json()['profile']['external_id']
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(LOGIN_URL, response.status_code, message=response.text)
            raise ValueError(
                'Hệ thống tạm thời gián đoạn. Chúng tôi xin lỗi về sự bất tiện này. Xin bạn hãy quay lại sau.')
        else:  # or response.status_code == 404
            error = 'Không đúng email hoặc mật khẩu đăng nhập'
            raise ValueError(error)

    def _sign_up_user(self, body, user_ip):
        logger.info(f'YouthRegistrationApi Signup {body}')
        if settings.ENVIRON == 'DEV':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.post(SIGNUP_URL, headers=headers, json=body)
        logger.info(f'YouthRegistrationApi Signup {response.status_code}{response.text}')
        if response.status_code == 201:
            if not response.json()['user_id']:
                raise ValueError('Hệ thống tạm thời gián đoạn. Chúng tôi xin lỗi về sự bất tiện này. Xin bạn hãy quay lại sau.')
            return response.json()['user_id']
        elif response.status_code == 409:
            _error = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập.'
            raise ValueError(_error)
        elif response.status_code == 441:
            _error = 'Email liên kết với tài khoản Facebook này đã đăng ký. Vui lòng đăng nhập bằng email đó hoặc đăng ký bằng tài khoản Facebook khác.'
            raise ValueError(_error)
        elif response.status_code == 442:
            _error = 'Email này liên kết với một tài khoản Facebook. Vui lòng đăng nhập với  Facebook.'
            raise ValueError(_error)
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(SIGNUP_URL, response.status_code, message=response.text)
            raise ValueError('Hệ thống tạm thời gián đoạn. Chúng tôi xin lỗi về sự bất tiện này. Xin bạn hãy quay lại sau.')
        else:  # or response.status_code == 404
            _error = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn'
            raise ValueError(_error)

    def sign_up_user(self, email, password, user_ip):
        body = {"email": email, "password": password,
                "finish_onboard": False, "username": email}
        return self._sign_up_user(body, user_ip)

    def sign_up_user_facebook(self, facebook_token, user_ip):
        body = {"facebook_token": facebook_token, "finish_onboard": False}
        return self._sign_up_user(body, user_ip)

    @staticmethod
    def password_check(passwd):
        if type(passwd) != str:
            raise ValueError('Mật khẩu phải là chuỗi ký tự')

        if len(passwd) < 1:
            raise ValueError('Mật khẩu không có ký tự')

        if len(passwd) > 20:
            raise ValueError('Mật khẩu dài hơn 20 ký tự')

        # # if not any(char.isdigit() for char in passwd):
        # #     print('Password should have at least one numeral')
        # #     val = False
        # #
        # # if not any(char.isupper() for char in passwd):
        # #     print('Password should have at least one uppercase letter')
        # #     val = False
        # #
        # # if not any(char.islower() for char in passwd):
        # #     print('Password should have at least one lowercase letter')
        # #     val = False
        #
        # SpecialSym = ['$', '@', '#', '%']
        # if not any(char in SpecialSym for char in passwd):
        #     print('Password should have at least one of the symbols $@#')
        #     val = False

    def _form_check(self, required_fields, data, check_func):
        try:
            for key in required_fields:
                if key not in data or not data[key]:
                    raise KeyError(key)
            check_func(data)
        except KeyError as e:
            logger.exception('YouthRegistrationApi')
            _ = {
                'name': 'Tên',
                'phone': 'Số điện thoại',
                'province': 'Tỉnh/TP',
                'district': 'Quận/Huyện',
                'dob': 'Ngày sinh',
                'school': 'Trường',
                'pupil_or_student': 'Học sinh hay sinh viên',
                'facebook_token': 'Xác nhận từ facebook (token)',
                'password': 'Mật khẩu',
            }
            key = str(e)[1:-1]
            missing = _.get(key, key)
            return HttpResponse(json.dumps({
                'messages': f'Thiêú {missing}',
                'error': True
            }), content_type='application/json', status=400)
        except ValueError as e:
            return HttpResponse(json.dumps({
                'messages': str(e),
                'error': True
            }), content_type='application/json', status=400)

        try:
            data['phone'] = self.check_format_phone(data['phone'])
        except ValueError:
            return HttpResponse(json.dumps({
                'messages': 'Số điện thoại không đúng',
                'error': True
            }), content_type='application/json', status=400)
        return False

    def form_check(self, _data):
        required_fields = ['name', 'phone', 'email', 'province',
                           'district', 'school', 'pupil_or_student', 'dob']

        def func(data):
            data['province_id'] = data['province']
            data['school_id'] = data['school']
            is_new_user = True if data['is_new_user'] == 'true' else False
            data['is_new_user'] = is_new_user
            email = data['email']
            if is_new_user:
                password = data['password']
                self.password_check(password)
                external_id = self.sign_up_user(email, password, data['user_ip'])
            else:
                external_id = data.get('user_id')
                if not external_id:
                    logger.warning('YouthRegistrationApi user_id empty')
                    raise ValueError(
                        'Hệ thống tạm thời gián đoạn. Chúng tôi xin lỗi về sự bất tiện này. Xin bạn hãy quay lại sau.')
            data['external_id'] = external_id

        return self._form_check(required_fields, _data, func)

    def post(self, request):
        user_ip = real_ip(request)
        try:
            data = request.POST.dict() or json.loads(request.body)
        except Exception as e:
            data = {}

        if not data:
            logger.warning('YouthRegistrationApi :: No data found')
            return HttpResponse(json.dumps(
                {'messages': "Thiếu thông tin", 'error': True}),
                content_type='application/json', status=400)
        logger.info(f'YouthRegistrationApi data {data}')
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
                    {'messages': "Hãy xác nhận bạn không phải là rô bốt", 'error': True}),
                    content_type='application/json', status=400)
        data['user_ip'] = user_ip
        _ = self.form_check(data)
        if _:
            return _
        try:
            _ = self.model.new(data)
            if 'email' in data:
                content = EMAIL_CONTENT_VN.format(name=data['name'], link=deep_link)
                email.send_mail_async(data['email'], 'Youth Union', content)
            self.send_sms(data['phone'], deep_link)
            instruction = 'Cảm ơn bạn đã tham gia, hãy làm theo hướng dẫn để tham dự chương trình.'
            return HttpResponse(json.dumps({
                'messages': deep_link,
                'error': False
            }), content_type='application/json', status=200)
        except ValueError as e:
            logger.info(f'YouthRegistrationApi {str(e)} {data}')
            messages = 'Email không đúng!'
            return HttpResponse(json.dumps({
                'messages': str(messages),
                'error': True
            }), content_type='application/json', status=400)
        except:
            logger.exception('YouthRegistrationApi')
            return HttpResponse(json.dumps({
                'messages': 'Hệ thống tạm thời gián đoạn. Chúng tôi xin lỗi về sự bất tiện này. Xin bạn hãy quay lại sau.',
                'error': True
            }), content_type='application/json', status=400)


class YouthFacebookApi(YouthRegistrationApi):
    def form_check(self, _data):
        required_fields = ['name', 'phone', 'facebook_token', 'province',
                           'district', 'school', 'pupil_or_student', 'dob']

        def func(data):
            data['province_id'] = data['province']
            data['school_id'] = data['school']
            is_new_user = True if data['is_new_user'] == 'true' else False
            data['is_new_user'] = is_new_user
            facebook_token = data['facebook_token']
            if is_new_user:
                external_id = self.sign_up_user_facebook(facebook_token, data['user_ip'])
            else:
                external_id = self.login_user_facebook(facebook_token, data['user_ip'])
            data['external_id'] = external_id

        return self._form_check(required_fields, _data, func)


class YouthLoginApi(YouthRegistrationApi):
    def post(self, request):
        user_ip = real_ip(request)
        try:
            data = request.POST.dict() or json.loads(request.body)
        except Exception as e:
            data = {}

        if not data:
            logger.warning('YouthRegistrationApi :: No data found')
            return HttpResponse(json.dumps(
                {'messages': "Thiếu thông tin", 'error': True}),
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
                    {'messages': "Hãy xác nhận bạn không phải là rô bốt", 'error': True}),
                    content_type='application/json', status=400)

        try:
            user_id = self.login_user(data['email'], data['password'], user_ip)
            return HttpResponse(json.dumps(
                {'user_id': user_id, 'error': False}),
                content_type='application/json', status=200)
        except ValueError as e:
            return HttpResponse(json.dumps(
                {'messages': str(e), 'error': True}),
                content_type='application/json', status=400)


class UnionUniversityView(View):
    def get(self, request):
        search = request.GET.get('search', '')
        list_ = YouthUnionUniversity.objects.all()
        if search != '':
            list_ = list_.filter(name__contains=search)

        if len(list_) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for item in list_:
            data.append({
                'id': item.school_id,
                'text': item.name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class UnionProvinceView(View):
    def get_provinces(self, list_province):
        data = []
        for province in list_province:
            data.append({
                'id': province.province_id,
                'text': province.name
            })
        districts = UnionDistrictView().get_districts(data[0]['id'])
        schools = UnionSchoolView().get_schools(data[0]['id'], districts[0]['id'])
        return {
            'provinces': data,
            'districts': districts,
            'schools': schools,
        }

    def get(self, request):
        search = request.GET.get('search', '')
        list_ = YouthUnionProvince.objects.all()
        if search != '':
            list_ = list_.filter(name__contains=search)

        if len(list_) == 0:
            return HttpResponse(json.dumps({
                'resp': {},
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        # data = []
        # for province in list_province:
        #     data.append({
        #         'id': province.province_id,
        #         'text': province.name
        #     })
        data = self.get_provinces(list_)
        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class UnionDistrictView(View):
    def get_districts(self, province):
        list_ = YouthUnionDistrict.objects.filter(province_id=province)
        data = []
        for item in list_:
            data.append({
                'id': item.district_id,
                'text': item.name
            })
        return data

    def get(self, request):
        province = request.GET.get('province', '1')
        search = request.GET.get('search', '')
        list_ = YouthUnionDistrict.objects.filter(
            province_id=province
        )
        if search != '':
            list_ = list_.filter(name__contains=search)

        if len(list_) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for item in list_:
            data.append({
                'id': item.district_id,
                'text': item.name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class UnionSchoolView(View):
    def get_schools(self, province, district):
        list_ = YouthUnionSchool.objects.filter(
            province_id=province,
            district_id=district
        )
        data = []
        for item in list_:
            data.append({
                'id': item.school_id,
                'text': item.name
            })
        return data

    def get(self, request):
        province = request.GET.get('province', '1')
        district = request.GET.get('district', '1')
        search = request.GET.get('search', '')
        list_ = YouthUnionSchool.objects.filter(
            province_id=province,
            district_id=district
        )
        if search != '':
            list_ = list_.filter(name__contains=search)

        if len(list_) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)

        data = []
        for item in list_:
            data.append({
                'id': item.school_id,
                'text': item.name
            })

        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)
