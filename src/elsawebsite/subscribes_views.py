from urllib.parse import quote_plus

from django.http import HttpResponse
from django.shortcuts import (render, redirect)
from django.utils.translation import ugettext_lazy
from ratelimit.decorators import ratelimit

from api.models import Subscription
from elsawebsite.utils.notification import backend_notification
from elsawebsite.utils.throttling import real_ip
from .crm_views import NewPaymentSubscription
from .landing_views import BaseLandingView
from .utils import *

logger = logging.getLogger(__name__)

DEFAULT_PREFIX = 'SUBSCRIPT'
sorry_message = ugettext_lazy('Service is not available! We are sorry for this inconvenient. Please try again later.')
not_found_message = ugettext_lazy('Sorry, we can not find your account, please try again later!')


class ProcessView(BaseLandingView):
    prefix = DEFAULT_PREFIX
    lang = ''
    country = ''
    captcha = False
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
        'captcha': captcha
    }

    def get_template(self):
        template_login = 'vn/subscribes/process.html'
        template_redeem = 'vn/subscribes/package.html'
        return template_login, template_redeem

    def after_login(self, request, template, context):
        context['prices'] = self.get_prices(request)
        context['email'] = request.POST.get('email')
        # context['phone'] = request.POST.get('phone')
        context['name'] = request.POST.get('name')
        context['discount_code'] = 'SUBSCRIPT'
        context['lead_source'] = 'subscribes_process'
        context['web_tracking_lead_source'] = 'subscribes'
        logger.info(f"Subscription Process: {context}")
        return render(request, template, context)

    def handle_login(self, request):
        email = request.POST.get('email')
        password = request.POST.get('password')
        request_type = request.POST.get('type')
        facebook_token = request.POST.get('facebook_token')

        # user_ip based on utils/throttling.py
        user_ip = real_ip(request)
        if not self.check_captcha(request):
            return ugettext_lazy('Invalid captcha')

        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_LOGIN_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            TOKEN = settings.PRODUCTION_TOKEN

        headers = {
            "x-access-token": TOKEN,
            "X-Forwarded-For": user_ip,
            "cf-connecting-ip": user_ip,
            "elsa-app": 'website'
        }

        # Check if it is a fb login
        if request_type == 'fb_login':
            if not facebook_token:
                return ugettext_lazy('Fail to login with facebook, please try again!')
            body = {"facebook_token": facebook_token}
        else:
            if not email or not password:
                return ugettext_lazy('Missing email or password')
            body = {"email": email, "password": password}
        logger.info(f"Login {LOGIN_URL}, {headers} email {email} facebook_token {facebook_token}")
        try:
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            logger.info(f"Login {LOGIN_URL}, {headers} response:  {response.status_code}, {response.text}")
            if response.status_code == 200:
                return response
            elif 500 <= response.status_code < 600:
                backend_notification(LOGIN_URL, response.status_code, message=response.text)
                return sorry_message
            else:  # or response.status_code == 404
                return 'Không đúng email hoặc mật khẩu đăng nhập'
        except:
            logger.info(f'Fail to request login server')
            return sorry_message

    def check_captcha(self, request):
        if self.captcha:
            user_ip = real_ip(request)
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': request.POST.get(u'g-recaptcha-response', None),
                'remoteip': user_ip,
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            return result
        return True

    def error_case(self, request, message=sorry_message):
        template_login, _ = self.get_template()
        return render(request, template_login, {'error': message, **self.captcha_context})

    # @method_decorator(ratelimit(key='ip', method='GET', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def get(self, request):
        set_lang(request, self.lang)
        self.country = get_ip(request)
        template_login, _ = self.get_template()
        return render(request, template_login, {**self.captcha_context})

    # @method_decorator(ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def post(self, request):
        set_lang(request, self.lang)
        self.country = get_ip(request)
        # Form Params
        server = request.POST.get('server')
        _, template_redeem = self.get_template()

        response = self.handle_login(request)
        if isinstance(response, str):
            return self.error_case(request, response)

        try:
            data = json.loads(response.text)
            session_token = data['session']
            if session_token.strip() == '':
                logger.warning('Login return empty session')
                return redirect('subscribes-process')
            profile = data.get('profile', {})
            is_b2b = len(profile.get('organizations', [])) > 0
            nova_mode = profile.get('nova_mode', False)
            session_context = {"server": server, "session_token": session_token, "is_b2b": is_b2b, "nova_mode": nova_mode}
            return self.after_login(request, template=template_redeem, context=session_context)
        except:
            logger.exception('Login return empty session')
            return redirect('subscribes-process')


class SignUpView(ProcessView):
    def get(self, request):
        return redirect('subscribes-process')

    def handle_signup(self, request):
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard').lower() == 'true' if request.POST.get('finish_onboard') else False
        facebook_token = request.POST.get('facebook_token')
        request_type = request.POST.get('type')
        user_ip = real_ip(request)
        context = {
            'status': 'error',
            'message': ''
        }
        if not self.check_captcha(request):
            context['message'] = ugettext_lazy('Invalid captcha')
            return context
        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        # check if it is a fb signup
        if request_type == "fb_signup":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body = {"email": email, "password": password,
                    "finish_onboard": finish_onboard, "username": username}
        # make call to user server
        logger.info(f"Subscription Signup {SIGNUP_URL}, {headers} email {email} facebook_token {facebook_token}")

        try:
            response = requests.post(SIGNUP_URL, headers=headers, json=body)
            logger.info(f"Subscription Signup {SIGNUP_URL}, {headers} response: {response.status_code}, {response.text}")
            if response.status_code == 201:
                context['status'] = 'success'
            elif response.status_code == 409:
                context['message'] = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập'
            elif 500 <= response.status_code < 600:  # 5xx
                context['message'] = sorry_message
                backend_notification(SIGNUP_URL, response.status_code, message=response.text)
            else:  # or response.status_code == 404
                context['message'] = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn'
        except:
            logger.exception(f'Fail to request signup server')
            context['message'] = sorry_message

        return context

    def post(self, request):
        response = self.handle_signup(request)

        if response['status'] == 'error':
            return self.error_case(request, response['message'])
        else:
            return redirect('subscribes-process')


def package(request):
    if request.method == 'GET':
        return redirect('subscribes-process')

    if request.method == 'POST':
        data = request.POST.dict()
        logger.info(f"Subscription Request: {data}")
        # TODO: save to crm -> crm_id (do on FE call /payment/ajax-payment)
        # TODO: save to subscription table
        Subscription.new(crm_id=data['record_id'],
                         email=data['email'],
                         membership=data['membership'],
                         name=data['name'],
                         phone=data['phone'],
                         session_token=data['session_token'],
                         user_ip=real_ip(request))

        return NewPaymentSubscription().handle_registration_form(request)


def resetPassword(request):
    if request.method == 'GET':
        return redirect('subscribes-process')

    if request.method == 'POST':
        set_lang(request)
        email = request.POST.get('email', '').strip()
        if settings.ELSA_STAGE in ('development', 'staging'):
            PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL
            TOKEN = settings.PRODUCTION_TOKEN
        PASSWORD_RESET_URL = PASSWORD_RESET_URL + quote_plus(email)
        user_ip = real_ip(request)
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        logger.info(f"Reset password {headers} -- {response.status_code}, {response.text}")
        print(f"Reset password {headers} -- {response.status_code}, {response.text}")
        context = {
            'status': 'error',
            'message': sorry_message
        }
        if response.status_code == 200:
            context['status'] = 'success'
            context['message'] = f"Một liên kết đã được gửi tới {email} để thay đổi mật khẩu của bạn. Vui lòng kiểm tra email của bạn và thư mục Spam"
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(PASSWORD_RESET_URL, response.status_code, message=response.text)
        else:  # or response.status_code == 404
            context['message'] = 'Địa chỉ email không chính xác'
        return HttpResponse(json.dumps(context), content_type='application/json')
