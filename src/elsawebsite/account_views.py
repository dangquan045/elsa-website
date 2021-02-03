from urllib.parse import quote_plus

from django.http import (HttpResponse)
from django.shortcuts import (redirect, render)
from django.utils.translation import ugettext_lazy
from django.views import View
from ratelimit.decorators import ratelimit

from elsawebsite.utils.notification import backend_notification
from .utils import *
from .utils.throttling import real_ip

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


def redeem(request, voucher, user_ip, session_token, country=''):
    logger.info(f'Redeem voucher {voucher} - ip: {user_ip} - session_token: {session_token}')
    template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
    template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
    server = request.POST.get('server')
    if not session_token:
        return render(request, template_login,
                      {'error': ugettext_lazy('Losing session, please login again!')})
    session_context = {"server": server, "session_token": session_token}
    if not voucher:
        session_context['error'] = ugettext_lazy('Missing voucher')
        return render(request, template_redeem, session_context)

    if settings.ELSA_STAGE in ('development', 'staging'):
        VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
    else:
        VOUCHER_BASE_URL = settings.VOUCHER_URL

    VOUCHER_URL = VOUCHER_BASE_URL + voucher.strip()

    response = handle_redeem(voucher, user_ip, session_token)
    if response is None:
        session_context['error'] = sorry_message
        return render(request, template_redeem, session_context)

    if 200 <= response.status_code < 300:
        # if response.status_code == 202:
        return render(request, 'pages/results.html', {
            'country': country,
            'voucher': voucher,
        })
    # check if user already adds voucher to account
    elif response.status_code == 400:
        try:
            error = json.loads(response.text)['message']
        except:
            error = response.text
            if 'Guest user are not allowed to perform this action' in error:
                return render(request, template_login,
                              {'error': ugettext_lazy('Guest user are not allowed to perform '
                                                      'this action, please login again!')})
            elif 'Invalid elsa auth credentials' in error:
                return render(request, template_login,
                              {'error': ugettext_lazy('Losing session, please login again!')})
            else:
                logger.warning('Redeem voucher: unexpected case')
        # customize message
        if 'Not able to redeem multiple FREE vouchers' in error:
            error = f'Bạn đã kích hoạt một mã miễn phí gần đây, không thể kích hoạt thêm' if country == 'VN' \
                else f"Sorry, you already redeem a free voucher recently, you can not redeem more"
        if 'depleted' in error:
            error = f'Mã kích hoạt {voucher} không chính xác hoặc đã hết hạn' if country == 'VN' \
                else f"Invalid Code or expired {voucher}"
        elif 'already' in error:
            if country == 'VN':
                error = f"Mã kích hoạt {voucher} đã được sử dụng. Nếu bạn cần hỗ trợ," \
                        f" xin vui lòng liên hệ với support@elsanow.io"
            else:
                error = f"Voucher {voucher} has been redeemed. If you need support, please contact support@elsanow.io"
        elif 'do not exist' in error:
            if country == 'VN':
                error = f"Mã kích hoạt {voucher} không tồn tại."
        session_context['error'] = error
        return render(request, template_redeem, session_context)
    elif 500 <= response.status_code < 600:  # 5xx
        backend_notification(VOUCHER_URL, response.status_code)
        session_context['error'] = sorry_message
        return render(request, template_redeem, session_context)
    else:  # or response.status_code == 404
        if country == 'VN':
            session_context['error'] = 'Mã kích hoạt không chính xác'
        else:
            session_context['error'] = 'Invalid Code'
        return render(request, template_redeem, session_context)


class LoginView(View):
    lang = ''
    country = ''
    captcha = False
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
        'captcha': captcha
    }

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

        print(f"Login {LOGIN_URL}, {headers} email {email} facebook_token {facebook_token}")

        try:
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            print(f"Login {LOGIN_URL}, {headers} response:  {response.status_code}, {response.text}")
            return response
        except:
            print(f'Fail to request login server')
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

    @ratelimit(key='ip', method='GET', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def get(self, request):
        set_lang(request, self.lang)
        self.country = get_ip(request)
        template_login, _ = self.get_template()
        return render(request, template_login, {**self.captcha_context})

    def get_template(self):
        # template_login = 'pages/login_vn.html' if self.country == 'VN' else 'pages/login.html'
        # template_redeem = 'pages/redeem_vn.html' if self.country == 'VN' else 'pages/redeem.html'
        template_login = 'pages/login.html'
        template_redeem = 'pages/redeem.html'
        return template_login, template_redeem

    def error_case(self, request, message=sorry_message):
        template_login, _ = self.get_template()
        return render(request, template_login, {'error': message, **self.captcha_context})

    def after_login(self, request, template, context):
        return render(request, template, context)

    @ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def post(self, request):
        set_lang(request, self.lang)
        self.country = get_ip(request)
        # Form Params
        voucher = request.POST.get('voucher')
        server = request.POST.get('server')
        country = self.country
        _, template_redeem = self.get_template()
        # user_ip based on utils/throttling.py
        user_ip = real_ip(request)

        response = self.handle_login(request)
        if isinstance(response, str):
            return self.error_case(request, response)

        if response.status_code == 200:
            try:
                session_token = json.loads(response.text)['session']
                print(session_token)
                # check if voucher exists in hidden field
                if session_token.strip() == '':
                    logger.warning('Login return empty session')
                    return redirect('login')
                session_context = {"server": server, "session_token": session_token}
                if voucher != "":
                    return redeem(request, voucher, user_ip, session_token, country=country)
                # TODO: customize to reused
                # render redeem form after login
                # return render(request, template_redeem, session_context)
                return self.after_login(request, template=template_redeem, context=session_context)
            except:
                logger.exception('Login return empty session')
                return redirect('login')

        elif 500 <= response.status_code < 600:  # 5xx
            if settings.ELSA_STAGE in ('development', 'staging'):
                LOGIN_URL = settings.STAGING_LOGIN_URL
            else:
                LOGIN_URL = settings.APP_LOGIN_URL
            backend_notification(LOGIN_URL, response.status_code)
            return self.error_case(request, sorry_message)

        else:  # or response.status_code == 404
            if country == 'VN':
                error = 'Không đúng email hoặc mật khẩu đăng nhập'
            else:
                error = 'Invalid email/password'
            return self.error_case(request, error)


class RedeemVoucherView(LoginView):

    @ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def post(self, request):
        set_lang(request, self.lang)
        logger.info(f"RedeemVoucherView: {request.POST.dict()}")
        # Params to post to user server
        session_token = request.POST.get('session_token')
        voucher = request.POST.get('voucher')
        user_ip = real_ip(request)
        country = get_ip(request)
        if not self.check_captcha(request):
            return self.error_case(request, ugettext_lazy('Invalid captcha'))
        return redeem(request, voucher, user_ip, session_token, country=country)


class RedeemVoucherVNView(RedeemVoucherView):
    lang = 'vi'


class SignUp(LoginView):

    def handle_signup(self, request):
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard').lower() == 'true' if request.POST.get('finish_onboard') else False
        facebook_token = request.POST.get('facebook_token')
        request_type = request.POST.get('type')
        user_ip = real_ip(request)
        if not self.check_captcha(request):
            return ugettext_lazy('Invalid captcha')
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
        logger.info(f"Signup {SIGNUP_URL}, {headers} email {email} facebook_token {facebook_token}")
        try:
            response = requests.post(SIGNUP_URL, headers=headers, json=body)
            logger.info(f"Signup {SIGNUP_URL}, {headers} response:  {response.status_code}, {response.text}")
            return {
                'response': response,
                'headers': headers,
                'body': body,
            }
        except:
            logger.exception(f'Fail to request signup server')
            return sorry_message

    def post(self, request):
        set_lang(request, self.lang)
        # form params
        server = request.POST.get('server')
        country = get_ip(request)
        _, template_redeem = self.get_template()

        if settings.ELSA_STAGE in ('development', 'staging'):
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL

        data = self.handle_signup(request)
        if isinstance(data, str):
            return self.error_case(request, data)

        response, headers, body = data['response'], data['headers'], data['body']

        if response.status_code == 201:
            # sign users in after they have successfully signed up
            try:
                login_response = requests.post(LOGIN_URL, headers=headers, json=body)
            except:
                logger.exception(f'Fail to request signup server')
                return self.error_case(request, sorry_message)
            logger.info(f"Login {LOGIN_URL}, {headers} response:  {login_response.status_code}, {login_response.text}")
            # get session token to pass to voucher
            try:
                session_token = json.loads(login_response.text)['session']
                if session_token.strip() == '':
                    logger.warning('Login signed-up-user return empty session')
                    return redirect('login')
                session_context = {"server": server, "session_token": session_token}
                if country == 'VN':
                    session_context['welcome_message'] = 'Chào mừng đã đến với Elsa!'
                else:
                    session_context['welcome_message'] = 'Welcome to Elsa!'
                return render(request, template_redeem, session_context)
            except:
                logger.warning('Login signed-up-user return empty session')
                return redirect('login')
        elif response.status_code == 409:
            _error = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập' if country == 'VN' else 'Email already exists. Please sign in.'
            return self.error_case(request, _error)
        elif 500 <= response.status_code < 600:  # 5xx
            backend_notification(SIGNUP_URL, response.status_code)
            return self.error_case(request, sorry_message)
        else:  # or response.status_code == 404
            _error = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn' if country == 'VN' else 'Please try again without special characters in your password'
            return self.error_case(request, _error)


def resetPassword(request):
    print(f'[ResetPasswordRequest] {request.POST.dict()}')
    if request.method == 'GET':
        return redirect('login')

    if request.method == 'POST':
        set_lang(request)
        email = request.POST.get('email', '').strip()
        server = request.POST.get('pw-server')
        country = get_ip(request)

        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'

        if not email:
            return render(request, template_login, {'error': ugettext_lazy('Missing email')})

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
        print(f'[ResetPasswordView] {PASSWORD_RESET_URL} [response] {response.status_code}, {response.text} '
              f'[headers] {headers}')
        logger.info(f"Reset password {headers} -- {response.status_code}, {response.text}")
        # message = json.loads(response.text)['message'] + ""
        message = "Một liên kết đã được gửi tới {} để thay đổi mật khẩu của bạn. Vui lòng kiểm tra email của bạn và thư mục Spam".format(
            email) if country == 'VN' else "A link was sent to {} to change your password. Please check your email and the Spam folder.".format(
            email)
        if response.status_code == 200:
            return render(request, template_login, {"error": message})
        if 500 <= response.status_code < 600:  # 5xx
            backend_notification(PASSWORD_RESET_URL, response.status_code)
            # return defaults.server_error(request, template_name='500.html')
            return render(request, template_login,
                          {"error": sorry_message})
        else:  # or response.status_code == 404
            error = 'Địa chỉ email không chính xác' if country == 'VN' else 'Invalid Email Address'
            return render(request, template_login, {"error": error})


class ResetPassView(View):
    def get(self, request):
        set_lang(request)
        hash = request.GET.get('h')
        if not hash:
            return redirect('login')
        return render(request, 'pages/reset-password.html', {"hash": hash})

    def post(self, request):
        set_lang(request)
        print(f'[ResetPassRequest] {request.POST.dict()}')
        hash = request.GET.get('h')
        server = request.GET.get('server')
        password = request.POST.get('password')
        user_ip = real_ip(request)
        LOGIN_URL = settings.PRODUCTION_URL + "/api/v1/password/reset"
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_URL + "/api/v1/password/reset"

        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN,
                   "X-Forwarded-For": user_ip,
                   "cf-connecting-ip": user_ip}
        data = {
            "hash": hash,
            "password": password
        }
        response = requests.post(LOGIN_URL, headers=headers, json=data)
        print(f'[ResetPassView] {LOGIN_URL} {response}')
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        if 500 <= response.status_code < 600:  # 5xx
            backend_notification(LOGIN_URL, response.status_code)
            return render(request, template_login,
                          {"error": sorry_message}, status=200)
        if 400 <= response.status_code < 500:
            logger.warning(f'reset pass 4xx error {response.status_code}, {response.text}')
        return HttpResponse(json.dumps({'status': response.status_code}), content_type='application/json',
                            status=response.status_code)


class Dashboard(View):
    captcha = True

    def get(self, request):
        set_lang(request)
        login_context = {
            'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
            'captcha': self.captcha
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
            'server': server
        }
        # get google captcha
        if self.captcha:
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
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                try:
                    session_token = json.loads(response.text)['session']
                    if session_token.strip() == '':
                        logger.warning('Login return empty session')
                        login_context['error'] = sorry_message
                        return render(request, 'pages/user-dash.html', login_context)
                    return render(request, 'pages/dashboard.html',
                                  {"session_token": session_token, "email": 'facebook',
                                   "facebook_token": facebook_token, "server": server})
                except:
                    login_context['error'] = sorry_message
                    return render(request, 'pages/user-dash.html', login_context)
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code)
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
                               "display": "none"})
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html',
                              {"error": sorry_message})
            else:  # or response.status_code == 404
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)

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
            logger.info(f"Delete Body:  {body} delete_headers {delete_headers} "
                        f"Response from delete: {response.text}, {response.status_code}")
            success_msg = ugettext_lazy("Your account was successfully deleted. If you changed your mind, please sign up again.")
            if response.status_code == 200:
                return render(request, 'pages/login.html', {"error": success_msg})
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code)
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
                session_token = json.loads(response.text)['session']
                if session_token.strip() == '':
                    login_context['error'] = sorry_message
                    return render(request, 'pages/user-dash.html', login_context)
                if result:
                    return render(request, 'pages/dashboard.html',
                                  {"session_token": session_token, "email": email,
                                   "password": password, "server": server})
                else:
                    login_context['error'] = ugettext_lazy('Only humans allowed!')
                    return render(request, 'pages/user-dash.html', login_context)
            if 500 <= response.status_code < 600:  # 5xx
                backend_notification(LOGIN_URL, response.status_code)
                login_context['error'] = sorry_message
                return render(request, 'pages/user-dash.html', login_context)
            else:  # or response.status_code == 404
                login_context['error'] = ugettext_lazy('Invalid email/password')
                return render(request, 'pages/user-dash.html', login_context)
