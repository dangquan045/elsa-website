import base64
from typing import Dict, Optional
from django.conf import settings
from django.shortcuts import (redirect, render)
from django.views import View, defaults
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
from ratelimit.decorators import ratelimit
from elsawebsite.utils.notification import backend_notification
from .utils.captcha import captcha_decorator
from .utils.security import login_api, signup_api
from .utils.throttling import real_ip
from .utils import *
from .utils import s3
from django.utils import translation
from django.utils.translation import ugettext_lazy

logger = logging.getLogger(__name__)

sorry_message = ugettext_lazy('Service is not available! We are sorry for this inconvenient. Please try again later.')
not_found_message = ugettext_lazy('Sorry, we can not find your account, please try again later!')


def handle_redeem(voucher, user_ip, session_token):
    if settings.ELSA_STAGE in ('development', 'staging'):
        TOKEN = settings.DEVELOPMENT_TOKEN
        VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
    else:
        TOKEN = settings.PRODUCTION_TOKEN
        VOUCHER_BASE_URL = settings.VOUCHER_URL

    headers = {"x-access-token": TOKEN,
               "x-session-token": session_token,
               "X-Forwarded-For": user_ip,
               "cf-connecting-ip": user_ip}
    VOUCHER_URL = VOUCHER_BASE_URL + voucher.strip()

    try:
        response = requests.post(VOUCHER_URL, headers=headers)
        logger.info(f'Redeem Voucher with voucher: {VOUCHER_URL} {voucher} - '
                    f'header: {headers} - response: {response.text} {response.status_code}')
        return response
    except:
        logger.exception(f'Redeem Voucher with voucher: {voucher} fail to request voucher server {headers}')
        return None


def render_login_template(request, context={}, status=200):
    template_login = 'pages/universal-signin.html'
    universal_signin_url = f"{settings.UNIVERSAL_SIGNIN_URL}?clientId={settings.UNIVERSAL_SIGNIN_CLIENT_ID}&redirectUrl={settings.DOMAIN}/app/activate-voucher-code"

    return render(request, template_name=template_login, context={**context,
                                                      'universal_signin_url': universal_signin_url,
                                                      'login_url': login_api(),
                                                      'signup_url': signup_api()}, status=status)


def redeem(request, voucher, user_ip, session_token, country='', is_b2b=False, nova_mode=False):
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
        'GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY': settings.GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY,
        'captcha': s3.IS_CAPTCHA['captcha']
    }
    logger.info(f'Redem voucher {voucher} - ip: {user_ip} - session_token: {session_token}')
    # template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
    template_redeem = 'pages/redeem.html'
    # template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
    # template_login = 'pages/login.html'
    server = request.POST.get('server')
    if not session_token:
        return render_login_template(request, {'error': ugettext_lazy('Session expired, please login again!'),
                       'captcha_invalid': ugettext_lazy('Invalid captcha')})
    session_context = {"server": server, "session_token": session_token, 'is_b2b': is_b2b, 'nova_mode': nova_mode,
                       'captcha_invalid': ugettext_lazy('Invalid captcha'),
                       **captcha_context}
    if not voucher:
        session_context['error'] = ugettext_lazy('Missing voucher')
        return render(request, template_redeem, session_context)

    if settings.ELSA_STAGE in ('development', 'staging'):
        TOKEN = settings.DEVELOPMENT_TOKEN
        VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
    else:
        TOKEN = settings.PRODUCTION_TOKEN
        VOUCHER_BASE_URL = settings.VOUCHER_URL
    headers = {"x-access-token": TOKEN,
               "x-session-token": session_token,
               "X-Forwarded-For": user_ip,
               "cf-connecting-ip": user_ip}
    VOUCHER_URL = VOUCHER_BASE_URL + voucher.strip()
    try:
        response = requests.post(VOUCHER_URL, headers=headers)
    except:
        logger.exception(f'Redeem Voucher with voucher: {voucher} fail to request voucher server {headers}')
        session_context['error'] = sorry_message
        return render(request, template_redeem, session_context)
    logger.info(f'Redeem Voucher with voucher: {VOUCHER_URL} {voucher} - header: {headers} - reponse: {response.text} {response.status_code}')
    if 200 <= response.status_code < 300:
        try:
            product_type = json.loads(response.text)['product_type']
        except:
            product_type = 'ELSA_SPEAK'

        if product_type == 'ELSA_SPEAK+SPEECH_ANALYZER':
            country = 'US'
            template = 'pages/redeem-result-bogosa.html'
        elif product_type == 'SPEECH_ANALYZER':
            template = 'pages/redeem-result-sa.html'
        else:
            template = 'pages/results.html'

        return render(request, template, {
            'country': country,
            'voucher': voucher,
            'product_type': product_type,
        })
    # check if user already adds voucher to account
    elif response.status_code == 400:
        try:
            error = json.loads(response.text)['message']
        except:
            error = response.text
            if 'Guest user are not allowed to perform this action' in error:
                return render_login_template(request,
                              {'error': ugettext_lazy('Guest user are not allowed to perform '
                                                      'this action, please login again!'),
                               'captcha_invalid': ugettext_lazy('Invalid captcha')})
            elif 'Invalid elsa auth credentials' in error:
                return render_login_template(request,
                              {'error': ugettext_lazy('Session expired, please login again!'),
                               'captcha_invalid': ugettext_lazy('Invalid captcha')})
            else:
                logger.warning('Redeem voucher: unexpected case')
        # customize message
        if 'Not able to redeem multiple FREE vouchers' in error:
            # error = f'Bạn đã kích hoạt một mã miễn phí gần đây, không thể kích hoạt thêm' if country == 'VN' \
            #     else f"Sorry, you already redeem a free voucher recently, you can not redeem more"
            error = ugettext_lazy('Sorry, you already redeem a free voucher recently, you can not redeem more')
        elif 'depleted' in error:
            # error = f'Mã kích hoạt {voucher} không chính xác hoặc đã hết hạn' if country == 'VN'\
            #     else f"Invalid Code or expired {voucher}"
            error = ugettext_lazy('Invalid Code or expired %(voucher)s') % {'voucher': voucher}
        elif 'already' in error:
            # if country == 'VN':
            #     error = f"Mã kích hoạt {voucher} đã được sử dụng. Nếu bạn cần hỗ trợ," \
            #             f" xin vui lòng liên hệ với support@elsanow.io"
            # else:
            #     error = f"Voucher {voucher} has been redeemed. If you need support, please contact support@elsanow.io"
            error = ugettext_lazy('Voucher %(voucher)s has been redeemed. If you need support, please contact support@elsanow.io') % {'voucher': voucher}
        elif 'do not exist' in error:
            # if country == 'VN':
            #     error = f"Mã kích hoạt {voucher} không tồn tại."
            error = ugettext_lazy('Voucher %(voucher)s does not exist') % {'voucher': voucher}
        session_context['note'] = 'Note: Was your code redeemed automatically? If yes, you cannot redeem the code again. Please try to download ELSA application and log in to your account to study.'
        session_context['error'] = error
        return render(request, template_redeem, session_context)
    elif response.status_code == 401:
        # try:
        #     error = json.loads(response.text)['message']
        # except:
        #     error = response.text
        return render_login_template(request,
                    {'error': ugettext_lazy('Invalid Session, please login again!'),
                    'captcha_invalid': ugettext_lazy('Invalid captcha')})
    elif 500 <= response.status_code < 600:  # 5xx
        backend_notification(VOUCHER_URL, response.status_code, message=response.text)
        session_context['error'] = sorry_message
        return render(request, template_redeem, session_context)
    else:  # or response.status_code == 404
        # if country == 'VN':
        #     session_context['error'] = 'Mã kích hoạt không chính xác'
        # else:
        #     session_context['error'] = 'Invalid Code'
        session_context['error'] = ugettext_lazy('Invalid Code')
        return render(request, template_redeem, session_context)


@captcha_decorator()
class LoginView(View):
    lang = ''
    country = ''
    captcha = s3.IS_CAPTCHA['captcha']
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
        'GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY': settings.GOOGLE_RECAPTCHA_INVISIBLE_SITE_KEY,
        'captcha': s3.IS_CAPTCHA
    }

    def check_capcha(self, request):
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
            if not result:
                logger.warning('Invalid captcha')
            return result
        return True

    # @method_decorator(ratelimit(key='ip', method='GET', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def get(self, request):
        self.captcha_context.update(s3.IS_CAPTCHA)
        self.captcha = self.captcha_context['captcha']
        set_lang(request, self.lang)
        self.country = get_ip(request)
        # template_login, _ = self.get_template()
        return render_login_template(request, {**self.captcha_context,
                                                'captcha_invalid': ugettext_lazy('Invalid captcha')})

    def get_template(self):
        # template_login = 'pages/login_vn.html' if self.country == 'VN' else 'pages/login.html'
        # template_redeem = 'pages/redeem_vn.html' if self.country == 'VN' else 'pages/redeem.html'
        template_login = 'pages/universal-signin.html'
        template_redeem = 'pages/redeem.html'
        return template_login, template_redeem

    def error_case(self, request, message=sorry_message):
        return render_login_template(request, {'error': message, **self.captcha_context,
                                                'captcha_invalid': ugettext_lazy('Invalid captcha')})

    def captcha_invalid_response(self, request):
        message = ugettext_lazy('Invalid captcha')
        return render_login_template(request, {'error': message, **self.captcha_context,
                                                'captcha_invalid': message})

    # @method_decorator(ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def post(self, request):
        self.captcha_context.update(s3.IS_CAPTCHA)
        self.captcha = self.captcha_context['captcha']
        set_lang(request, self.lang)
        self.country = get_ip(request)
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        voucher = request.POST.get('voucher')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        facebook_token = request.POST.get('facebook_token')
        country = self.country
        _, template_redeem = self.get_template()

        # user_ip based on utils/throttling.py
        user_ip = real_ip(request)
        # if not facebook_token:
        #     if not self.check_capcha(request):
        #         return self.error_case(request, ugettext_lazy('Invalid captcha'))

        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_LOGIN_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            TOKEN = settings.PRODUCTION_TOKEN
        if request.POST.get('login_url'):
            LOGIN_URL = request.POST.get('login_url')
            headers = {}
        else:
            headers = {
                "x-access-token": TOKEN,
                "X-Forwarded-For": user_ip,
                "cf-connecting-ip": user_ip,
                "elsa-app": 'website'
            }

        # Check if it is a fb login
        if request_type == 'fb_login':
            if not facebook_token:
                return self.error_case(request, ugettext_lazy('Fail to login with facebook, please try again!'))
            body = {"facebook_token": facebook_token}
        elif request_type == 'apple_login':
            apple_token = request.POST.get('apple_token')
            apple_code = request.POST.get('apple_code')
            body = {
                'apple_token': apple_code,
                'apple_client_id': 'com.elsaspeak.speechanalyzer'
            }
        elif request_type == 'google_login':
            google_access_token = request.POST.get('google_access_token', '')
            google_id_token = request.POST.get('google_id_token', '')
            body = {
                'google_token': google_id_token,
                'email': email,
                "google_client_id": "111373558431945137776"
            }
        else:
            if not email or not password:
                return self.error_case(request, ugettext_lazy('Missing email or password'))
            body = {"email": email, "password": password}
        print(f"Login {LOGIN_URL}, {headers} email {email} facebook_token {facebook_token}")
        try:
            response = requests.post(LOGIN_URL, headers=headers, json=body)
        except:
            print(f'Fail to request login server')
            return self.error_case(request, sorry_message)
        logger.warning(f"Login {LOGIN_URL}, {headers} response:  {response.status_code}, {response.text}")
        if response.status_code == 200:
            try:
                data = json.loads(response.text)
                session_token = data['session']
                # check if voucher exists in hidden field
                if session_token.strip() == '':
                    logger.warning('Login return empty session')
                    return redirect('login')
                profile = data.get('profile', {})
                is_b2b = profile.get('is_b2b_user', False)
                nova_mode = profile.get('nova_mode', False)
                session_context = {"server": server, "session_token": session_token, 'is_b2b': is_b2b, 'nova_mode': nova_mode,
                                   'captcha_invalid': ugettext_lazy('Invalid captcha')}
                if voucher != "":
                    return redeem(request, voucher, user_ip, session_token, country=country, is_b2b=is_b2b, nova_mode=nova_mode)
                # render redeem form after login
                return render(request, template_redeem, {**session_context, **self.captcha_context})
            except:
                logger.exception('Login return empty session')
                return redirect('login')
        elif response.status_code == 403:
            _error = ugettext_lazy(
                'Rquest timeout. Please try again.')
            return self.error_case(request, _error)
        elif response.status_code == 441:
            if request_type == 'apple_signup' or request_type == "apple_login":
                _error = ugettext_lazy('The email of this Apple account is already registered. Please sign in with the email account, or use a different Apple account.')
            elif request_type == 'google_signup' or request_type == "google_login":
                _error = ugettext_lazy('The email of this Google account is already registered. Please sign in with the email account, or use a different Google account.')
            elif request_type == 'fb_signup' or request_type == "fb_login":
                _error = ugettext_lazy('The email of this Facebook account is already registered. Please sign in with the email account, or use a different Facebook account.')
            else:
                _error = ugettext_lazy('The email of this account is already registered. Please sign in with the email, or use a different account.')
            return self.error_case(request, _error)
        elif response.status_code == 442:
            _error = ugettext_lazy('This email address is already linked to a Facebook account. Please login via Facebook.')
            return self.error_case(request, _error)
        elif response.status_code == 443:
            _error = ugettext_lazy('This email address is already linked to a Google account. Please login via Google.')
            return self.error_case(request, _error)
        elif response.status_code == 444:
            _error = ugettext_lazy("This email address is already linked to a Apple account. Please login via Apple.")
            return self.error_case(request, _error)
        elif response.status_code == 422:
            _error = ugettext_lazy("Password must contain at least 8 characters, at least one uppercase character and at least one number or one special character @!&#34;#$&#37;&'()*+,-./:;<=>?")
            return self.error_case(request, _error)
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(LOGIN_URL, response.status_code, message=response.text)
            return self.error_case(request, sorry_message)
        elif response.status_code == 404:
            # try:
            #     x = SignUp()
            #     x.captcha = False
            #     return x.post(request)
            # except:
            #     pass
            if not request_type or request_type == 'login':
                _error = ugettext_lazy("Wrong email or password")
            else:
                _error = ugettext_lazy("This account does not exist.")
        # else:  # or response.status_code == 404
            # if country == 'VN':
            #     error = 'Không đúng email hoặc mật khẩu đăng nhập'
            # else:
            #     error = 'Invalid email/password'
            # error = ugettext_lazy('Invalid email/password')
            return self.error_case(request, _error)
        else:  # unknown cases
            _error = ugettext_lazy('Something goes wrong. Please try again.')
            # return self.error_case(request, _error)


@captcha_decorator()
class RedeemVoucherView(LoginView):

    @classmethod
    def _decode_auth_data(cls, encoded_auth_data: str) -> Optional[Dict]:
        try:
            return json.loads(base64.b64decode(encoded_auth_data.replace('"', '')).decode("utf-8"))
        except:
            return None
        
    @classmethod
    def _get_user_profile(cls, access_token: str):
        try:
            resp = requests.get(
                f'{settings.BE_HOST}/user/api/v1/account',
                headers={
                    'x-session-token': access_token,
                    "Accept": "application/json"
                }
            )

            resp_data = resp.json()
            logger.info('[UNIVERSAL_SIGNIN][CRM] Get user profile success')
            return resp_data
        except Exception as e:
            logger.error("[UNIVERSAL_SIGNIN][CRM] Get user profile failed by {e}")
            return None

    def captcha_invalid_response(self, request):
        _, template_redeem = self.get_template()
        message = ugettext_lazy('Invalid captcha')
        return render(request, template_redeem, {'error': message, **self.captcha_context,
                                                 'captcha_invalid': message})
    
    def get(self, request):

        encoded_auth_data = request.COOKIES.get('auth_data', None)
        logger.info(f"[UNIVERSAL_SIGNIN][REDEEM_VOUCHER] {'found' if encoded_auth_data else 'not found'} encoded_auth_data")

        _, template_redeem = self.get_template()
        login_url = f"{settings.UNIVERSAL_SIGNIN_URL}?clientId={settings.UNIVERSAL_SIGNIN_CLIENT_ID}&redirectUrl={request.build_absolute_uri()}"
        logout_url = f"{settings.UNIVERSAL_SIGNIN_URL}/logout?redirectUrl={request.build_absolute_uri()}"

        login_context = {
            **self.captcha_context,
            'is_login': False,
            'universal_signin_url': login_url,
            'captcha_invalid': ugettext_lazy('Invalid captcha'),
        }

        if not encoded_auth_data:
            return render(request, template_redeem, login_context)
        
        decoded_auth_data = self._decode_auth_data(encoded_auth_data)
        if not decoded_auth_data:
            return render(request, template_redeem, login_context)
        
        access_token = decoded_auth_data.get('access_token')
        user_profile = self._get_user_profile(access_token)

        if not access_token or not user_profile:
            return render(request, template_redeem, login_context)

        voucher = request.GET.get('voucher')

        session_context = {
            "server": '', 
            "session_token": access_token, 
            'is_b2b': user_profile.get('is_b2b_user'), 
            'nova_mode': user_profile.get('nova_mode'),
            'user_email': user_profile.get('email'),
            'logout_url': logout_url,
            'captcha_invalid': ugettext_lazy('Invalid captcha')
        }
        
        
        return render(request, template_redeem, {
            **session_context, 
            **self.captcha_context,
            'is_login': True,
            'voucher': voucher
        })


    # @method_decorator(ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def post(self, request):
        self.lang = translation.get_language()
        self.captcha_context.update(s3.IS_CAPTCHA)
        self.captcha = self.captcha_context['captcha']
        # temporary: do not require user to click captcha more
        # if not self.check_capcha(request):
        #     return self.error_case(request, ugettext_lazy('Invalid captcha'))
        set_lang(request, self.lang)
        logger.info(f"RedeemVoucherView: {request.POST.dict()}")
        # Params to post to user server
        session_token = request.POST.get('session_token')
        voucher = request.POST.get('voucher')
        is_b2b = request.POST.get('is_b2b', 'false').lower() == 'true'
        nova_mode = request.POST.get('nova_mode', 'false').lower() == 'true'
        user_ip = real_ip(request)
        country = get_ip(request)
        return redeem(request, voucher, user_ip, session_token, country=country, is_b2b=is_b2b, nova_mode=nova_mode)


@captcha_decorator()
class SignUp(LoginView):

    def post(self, request):
        self.captcha_context.update(s3.IS_CAPTCHA)
        self.captcha = self.captcha_context['captcha']
        set_lang(request, self.lang)
        # form params
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard').lower() == 'true' if request.POST.get('finish_onboard') else False
        facebook_token = request.POST.get('facebook_token')
        apple_token = request.POST.get('apple_code', '')
        google_access_token = request.POST.get('google_access_token', '')
        google_id_token = request.POST.get('google_id_token', '')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        user_ip = real_ip(request)
        country = get_ip(request)
        _, template_redeem = self.get_template()
        # if not self.check_capcha(request):
        #     return self.error_case(request, ugettext_lazy('Invalid captcha'))
        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        if request.POST.get('login_url'):
            LOGIN_URL = request.POST.get('login_url')
            headers = {}
        if request.POST.get('signup_url'):
            SIGNUP_URL = request.POST.get('signup_url')
            headers = {}
        else:
            headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        # check if it is a fb signup
        if request_type == "fb_signup" or request_type == "fb_login":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}

        elif request_type == 'apple_signup' or request_type == "apple_login":
            body = {
                'apple_token': apple_token,
                'apple_client_id': 'com.elsaspeak.speechanalyzer',
                "finish_onboard": finish_onboard
            }

        elif request_type == 'google_signup' or request_type == "google_login":
            body = {
                'google_token': google_id_token,
                'email': email,
                "google_client_id": "111373558431945137776",
                "finish_onboard": finish_onboard
            }

        else:
            body = {"email": email, "password": password,
                    "finish_onboard": finish_onboard, "username": username}
        # make call to user server
        logger.info(f"Signup {SIGNUP_URL}, {headers} email {email} facebook_token {facebook_token}")
        logger.warning(f"Samah request:  {SIGNUP_URL}{headers}{body}")
        try:
            response = requests.post(SIGNUP_URL, headers=headers, json=body)
            logger.warning(f"Samah response:  {response.status_code}, {response.text}")
        except:
            logger.exception(f'Fail to request signup server')
            return self.error_case(request, sorry_message)
        logger.info(f"Signup {SIGNUP_URL}, {headers} response:  {response.status_code}, {response.text}")
        if response.status_code == 201:
            # sign users in after they have successfully signed up
            logger.info(f"Login {LOGIN_URL}, {headers}  email {email} facebook_token {facebook_token}")
            try:
                login_response = requests.post(LOGIN_URL, headers=headers, json=body)
                logger.warning(f"Samah response:  {login_response.status_code}, {login_response.text}")
            except:
                logger.exception(f'Fail to request signup server')
                return self.error_case(request, sorry_message)
            logger.info(f"Login {LOGIN_URL}, {headers} response:  {login_response.status_code}, {login_response.text}")
            # get session token to pass to voucher
            try:
                data = json.loads(response.text)
                session_token = data['session']
                if session_token.strip() == '':
                    logger.warning('Login signed-up-user return empty session')
                    return redirect('login')
                profile = data.get('profile', {})
                is_b2b = profile.get('is_b2b_user', False)
                nova_mode = profile.get('nova_mode', False)
                session_context = {"server": server, "session_token": session_token, 'is_b2b': is_b2b, 'nova_mode': nova_mode,
                                   'captcha_invalid': ugettext_lazy('Invalid captcha')}
                # if country == 'VN':
                #     session_context['welcome_message'] = 'Chào mừng đã đến với Elsa!'
                # else:
                #     session_context['welcome_message'] = 'Welcome to Elsa!'
                session_context['welcome_message'] = ugettext_lazy('Welcome to Elsa!')
                return render(request, template_redeem, {**session_context, **self.captcha_context})
            except:
                logger.warning('Login signed-up-user return empty session')
                return redirect('login')
        elif response.status_code in (200, 204):
             # get session token to pass to voucher
            try:
                data = json.loads(response.text)
                session_token = data['session']
                if session_token.strip() == '':
                    logger.warning('Login signed-up-user return empty session')
                    return redirect('login')
                profile = data.get('profile', {})
                is_b2b = profile.get('is_b2b_user', False)
                nova_mode = profile.get('nova_mode', False)
                session_context = {"server": server, "session_token": session_token, 'is_b2b': is_b2b, 'nova_mode': nova_mode,
                                   'captcha_invalid': ugettext_lazy('Invalid captcha')}
                # if country == 'VN':
                #     session_context['welcome_message'] = 'Chào mừng đã đến với Elsa!'
                # else:
                #     session_context['welcome_message'] = 'Welcome to Elsa!'
                session_context['welcome_message'] = ugettext_lazy('Welcome to Elsa!')
                return render(request, template_redeem, {**session_context, **self.captcha_context})
            except:
                logger.warning('Login signed-up-user return empty session')
                return redirect('login')
        elif response.status_code == 403:
            _error = ugettext_lazy(
                'Rquest timeout. Please try again.')
            return self.error_case(request, _error)
        elif response.status_code == 409:
            _error = ugettext_lazy('There is an ELSA account with the same email address. Please log in or use a different account.')
            return self.error_case(request, _error)
        elif response.status_code == 441:
            if request_type == 'apple_signup' or request_type == "apple_login":
                _error = ugettext_lazy('The email of this Apple account is already registered. Please sign in with the email account, or use a different Apple account.')
            elif request_type == 'google_signup' or request_type == "google_login":
                _error = ugettext_lazy('The email of this Google account is already registered. Please sign in with the email account, or use a different Google account.')
            elif request_type == 'fb_signup' or request_type == "fb_login":
                _error = ugettext_lazy('The email of this Facebook account is already registered. Please sign in with the email account, or use a different Facebook account.')
            else:
                _error = ugettext_lazy('The email of this account is already registered. Please sign in with the email, or use a different account.')
            return self.error_case(request, _error)
        elif response.status_code == 442:
            _error = ugettext_lazy('This email address is already linked to a Facebook account. Please login via Facebook.')
            return self.error_case(request, _error)
        elif response.status_code == 443:
            _error = ugettext_lazy('This email address is already linked to a Google account. Please login via Google.')
            return self.error_case(request, _error)
        elif response.status_code == 444:
            _error = ugettext_lazy("This email address is already linked to a Apple account. Please login via Apple.")
            return self.error_case(request, _error)
        elif response.status_code == 422:
            _error = ugettext_lazy("Password must contain at least 8 characters, at least one uppercase character and at least one number or one special character @!&#34;#$&#37;&'()*+,-./:;<=>?")
            return self.error_case(request, _error)
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(SIGNUP_URL, response.status_code, message=response.text)
            return self.error_case(request, sorry_message)
        else:  # or response.status_code == 404
            # _error = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn' if country == 'VN' else 'Please try again without special characters in your password'
            _error = ugettext_lazy('Something goes wrong. Please try again.')
            # return self.error_case(request, _error)


def resetPassword(request):
    if request.method == 'GET':
        return redirect('login')

    if request.method == 'POST':
        set_lang(request)
        email = request.POST.get('email', '').strip()
        server = request.POST.get('pw-server')
        # country = get_ip(request)

        # template_login = 'pages/login.html'

        if not email:
            return render_login_template(request, {'error': ugettext_lazy('Missing email'),
                                                    'captcha_invalid': ugettext_lazy('Invalid captcha')})

        if settings.ELSA_STAGE in ('development', 'staging'):
            PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL + email
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
            TOKEN = settings.PRODUCTION_TOKEN
        user_ip = real_ip(request)
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        logger.info(f"Reset password {headers} -- {response.status_code}, {response.text}")
        # message = json.loads(response.text)['message'] + ""
        message = "A link was sent to {} to change your password. Please check your email and the Spam folder.".format(email)
        if response.status_code == 200:
            return render_login_template(request, {"error": message,
                                                    'captcha_invalid': ugettext_lazy('Invalid captcha')})
        if 500 <= response.status_code < 600:  # 5xx
            backend_notification(PASSWORD_RESET_URL, response.status_code, message=response.text)
            # return defaults.server_error(request, template_name='500.html')
            return render_login_template(request,
                          {"error": sorry_message,
                           'captcha_invalid': ugettext_lazy('Invalid captcha')})
        else:  # or response.status_code == 404
            # error = 'Địa chỉ email không chính xác' if country == 'VN' else 'Invalid Email Address'
            error = ugettext_lazy('Invalid Email Address')
            return render_login_template(request, {"error": error,
                                                    'captcha_invalid': ugettext_lazy('Invalid captcha')})


class ResetPassView(View):
    def get(self, request):
        set_lang(request)
        hash = request.GET.get('h')
        universal_signin_reset_password_url = f"{settings.UNIVERSAL_SIGNIN_URL}/forgot-password?clientId={settings.UNIVERSAL_SIGNIN_CLIENT_ID}&redirectUrl={settings.DOMAIN}/app/activate-voucher-code"
        redirect_url = request.GET.get('redirect_url', "/login")
        if not hash:
            return redirect(universal_signin_reset_password_url)
        return render(request, 'pages/reset-password.html', {"hash": hash, "redirect_url": redirect_url,
                                                             'captcha_invalid': ugettext_lazy('Invalid captcha')})

    def post(self, request):
        set_lang(request)
        hash = request.GET.get('h')
        server = request.GET.get('server')
        password = request.POST.get('password')
        user_ip = real_ip(request)
        LOGIN_URL = settings.PRODUCTION_URL + "/api/v1/password/reset"
        TOKEN = settings.PRODUCTION_TOKEN
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_URL + "/api/v1/password/reset"
            TOKEN = settings.DEVELOPMENT_TOKEN

        headers = {
            "x-access-token": TOKEN,
            "X-Forwarded-For": user_ip,
            "cf-connecting-ip": user_ip
        }
        data = {
            "hash": hash,
            "password": password
        }
        response = requests.post(LOGIN_URL, headers=headers, json=data)
        print(f'reset pass: {LOGIN_URL} headers={headers} json={data} status_code={response.status_code} text={response.text}')
        # country = get_ip(request)
        # template_login = 'pages/login.html'
        if 500 <= response.status_code < 600:  # 5xx
            backend_notification(LOGIN_URL, response.status_code, message=response.text)
            return render_login_template(request,
                          {"error": sorry_message,
                           'captcha_invalid': ugettext_lazy('Invalid captcha')}, status=200)
        if 400 <= response.status_code < 500:
            logger.warning(f'reset pass 4xx error {response.status_code}, {response.text}')
        return HttpResponse(json.dumps({'status': response.status_code}), content_type='application/json',
                            status=response.status_code)


class Dashboard(View):
    captcha = True

    def get(self, request):
        set_lang(request)
        login_context = {
            'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
            'captcha': self.captcha,
            'captcha_invalid': ugettext_lazy('Invalid captcha'),
            'login_url': login_api(),
        }
        return render(request, 'pages/user-dash.html', login_context)

    def post(self, request):
        set_lang(request)
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        request_type = request.POST.get('type')
        facebook_token = request.POST.get('facebook_token')
        server = request.POST.get('server')
        user_ip = real_ip(request)
        login_context = {
            'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
            'captcha': self.captcha,
            'server': server,
            'captcha_invalid': ugettext_lazy('Invalid captcha'),
            'login_url': login_api(),
        }
        # get google captcha
        result = True
        if not facebook_token:
            if self.captcha and request_type not in ('downloadData', 'delete'):
                CAPTCHA_URL = settings.CAPTCHA_URL
                values = {
                    'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                    'response': request.POST.get(u'g-recaptcha-response', None),
                    'remoteip': user_ip,
                }
                captcha_response = requests.post(CAPTCHA_URL, params=values)
                result = json.loads(captcha_response.text)['success']
            else:
                result = True
        if not result:
            logger.warning('Invalid captcha')
            login_context['error'] = ugettext_lazy('Only humans allowed!')
            return render(request, 'pages/user-dash.html', login_context)
        # change urls and tokens if there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_LOGIN_URL
            DOWNLOAD_DATA_URL = settings.STAGING_DOWNLOAD_DATA_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            DELETE_URL = settings.STAGING_DELETE_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            DOWNLOAD_DATA_URL = settings.DOWNLOAD_DATA_URL
            TOKEN = settings.PRODUCTION_TOKEN
            DELETE_URL = settings.DELETE_URL
        user_ip = real_ip(request)
        if request.POST.get('login_url'):
            LOGIN_URL = request.POST.get('login_url')
            headers = {}
        else:
            headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                try:
                    data = json.loads(response.text)
                    session_token = data['session']
                    if session_token.strip() == '':
                        logger.warning('Login return empty session')
                        login_context['error'] = sorry_message
                        return render(request, 'pages/user-dash.html', login_context)
                    profile = data.get('profile', {})
                    is_b2b = profile.get('is_b2b_user', False)
                    nova_mode = profile.get('nova_mode', False)
                    return render(request, 'pages/dashboard.html',
                                  {"session_token": session_token, "email": 'facebook',
                                   "facebook_token": facebook_token, "server": server, "is_b2b": is_b2b, "nova_mode": nova_mode})
                except:
                    login_context['error'] = sorry_message
                    return render(request, 'pages/user-dash.html', login_context)
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code, message=response.text)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            else:  # or response.status_code == 404
                login_context['error'] = ugettext_lazy('Invalid email/password')
                return render(request, 'pages/user-dash.html', login_context)

        # handle download data request
        elif request_type == 'downloadData':
            session_token = request.POST.get('session-token')
            if session_token.strip() == '':
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            download_data_headers = {"x-access-token": TOKEN,
                                     "x-session-token": session_token,
                                     "X-Forwarded-For": user_ip,
                                     "cf-connecting-ip": user_ip}
            response = requests.get(DOWNLOAD_DATA_URL + email, headers=download_data_headers)

            if response.status_code == 202:
                return render(request, 'pages/dashboard.html',
                              {"success_msg": ugettext_lazy("A link to download your data has been sent to your email"),
                               "display": "none",
                               'captcha_invalid': ugettext_lazy('Invalid captcha')})
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code, message=response.text)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html',
                              {"error": sorry_message,
                               'captcha_invalid': ugettext_lazy('Invalid captcha')}, status=response.status_code)
            else:  # or response.status_code == 404
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context, status=response.status_code)

        # handle delete request form. This elif allows using post as a faux delete request
        elif request_type == 'delete':
            session_token = request.POST.get('session-token')
            if session_token.strip() == '':
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            facebook_token = request.POST.get('facebook_token')
            delete_headers = {"x-access-token": TOKEN,
                              "x-session-token": session_token,
                              "X-Forwarded-For": user_ip,
                              "cf-connecting-ip": user_ip}
            logger.debug("delete_headers", delete_headers)
            if email == 'facebook':
                body = {"type": "facebook", "facebook_token": facebook_token}
            else:
                body = {"email": email, "password": password}
            response = requests.delete(DELETE_URL, headers=delete_headers, json=body)
            logger.info(f"Delete Body:  {body} delete_headers {delete_headers} Response from delete: {response.text}, {response.status_code}")
            success_msg = ugettext_lazy("Your account was successfully deleted. If you changed your mind, please sign up again.")
            if response.status_code == 200:
                return render_login_template(request, {"error": success_msg,
                                                            'captcha_invalid': ugettext_lazy('Invalid captcha')})
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code, message=response.text)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            else:  # or response.status_code == 404
                login_context['error'] = ugettext_lazy('Your account was not deleted. Please try again.')
                return render(request, 'pages/user-dash.html', login_context)

        # regular email and password flow
        else:
            # Make call to user server
            body = {"email": email, "password": password}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                data = json.loads(response.text)
                session_token = data['session']
                if session_token.strip() == '':
                    login_context['error'] = sorry_message
                    return render(request, 'pages/user-dash.html', login_context)
                if result:
                    profile = data.get('profile', {})
                    is_b2b = profile.get('is_b2b_user', False)
                    nova_mode = profile.get('nova_mode', False)
                    return render(request, 'pages/dashboard.html',
                                  {"session_token": session_token, "email": email,
                                   "password": password, "server": server, "is_b2b": is_b2b, "nova_mode": nova_mode,
                                   'captcha_invalid': ugettext_lazy('Invalid captcha')})
                else:
                    login_context['error'] = ugettext_lazy('Only humans allowed!')
                    return render(request, 'pages/user-dash.html', login_context)
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code, message=response.text)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            else:  # or response.status_code == 404
                login_context['error'] = ugettext_lazy('Invalid email/password')
                return render(request, 'pages/user-dash.html', login_context)
