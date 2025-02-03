from elsawebsite.utils.throttling import real_ip
from elsawebsite.utils.website import get_ip, set_lang

import json
import logging
import requests

from django.conf import settings
from django.views import View
from django.http import HttpResponse
from elsawebsite.utils.notification import backend_notification, notify_stakeholder
from django.utils.translation import ugettext
import hashlib
import hmac
import time
from urllib.parse import urlparse
from requests import Request, Session

from logs.context import create_log_context_decorator_for_class
from logs.message import build_message
from logs.logger import ELSALog

PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)

sorry_message = ugettext(
    'Service is not available! We are sorry for this inconvenient. Please try again later.')
not_found_message = ugettext(
    'Sorry, we can not find your account, please try again later!')


@create_log_context_decorator_for_class(scope='login', logger=__name__, slack_channel='server')
class LoginView(View):
    http_method_names = ['post']
    lang = ''
    country = ''
    captcha = True
    
    def check_capcha(self, request):
        token = ''
        try:
            if self.captcha:
                token = json.loads(request.body).get('token', None)
                user_ip = real_ip(request)
                CAPTCHA_URL = settings.CAPTCHA_URL
                values = {
                    'secret': settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY,
                    'response': json.loads(request.body).get('token', None),
                    'remoteip': user_ip,
                }
                captcha_response = requests.post(CAPTCHA_URL, params=values)
                result = json.loads(captcha_response.text)['success']
                return result
        except:
            msg = build_message(function_name='login_api_post',
                                step_purpose='Check captcha')
            ELSALog().warning(msg, extra={'captcha_token': token})
        return True

    # @method_decorator(ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True))
    def post(self, request):
        try:
            data = json.loads(request.body.decode('utf-8'))
        except:
            # logger.exception(f'login api - request.body: {request.body}')
            msg = build_message(function_name='login_api_post', step_purpose='Convert request.body into JSON')
            ELSALog().warning(msg, extra={'request.body': request.body})
            json_resp = {
                "success": False,
                "error_code": "INVALID_DATA",
                "msg": "Invalid data. Please try to login again!"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        if not self.check_capcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        set_lang(request, self.lang)
        # form params
        request_type = data.get('type', 'basic')
        username = data.get('username', '')
        email = data.get('email', '')
        if email:
            self.set_user({'email': email, 'username': username})
        password = data.get('password')
        finish_onboard = data.get('finish_onboard', False)
        facebook_token = data.get('facebook_token', '')
        apple_token = data.get('apple_code', '')
        google_access_token = data.get('google_access_token', '')
        google_id_token = data.get('google_id_token', '')
        server = data.get('server', '')


        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_LOGIN_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            TOKEN = settings.PRODUCTION_TOKEN
        if data.get('login_url'):
            LOGIN_URL = data.get('login_url')
            headers = {}
        else:
            user_ip = real_ip(request)
            # country = get_ip(request)
            headers = {
                "x-access-token": TOKEN,
                "X-Forwarded-For": user_ip,
                "cf-connecting-ip": user_ip,
                "elsa-app": 'website'
            }

        # Check if it is a fb login
        if request_type == 'fb_login':
            if not facebook_token:
                msg = build_message(function_name='login_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to login with facebook, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {"facebook_token": facebook_token, 'email': email}
        elif request_type == 'apple_login':
            if not apple_token:
                msg = build_message(function_name='login_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to login with apple, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {
                'apple_token': apple_token,
                'email': email,
                'apple_client_id': 'com.elsaspeak.speechanalyzer'
            }
        elif request_type == 'google_login':
            if not google_id_token or not email:
                msg = build_message(function_name='login_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to login with google, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {
                'google_token': google_id_token,
                'email': email,
                "google_client_id": "111373558431945137776"
            }
        else:
            if not email or not password:
                msg = build_message(function_name='login_api_post',
                                    step_purpose=f'Check email password',
                                    message='missing email/password')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing email/password'})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Missing email or password')}),
                    content_type='application/json',
                    status=400
                )
            body = {"email": email, "password": password}
        # print(f"Login {LOGIN_URL}, {headers} email {email} facebook_token {facebook_token}")
        try:
            # try:
            #     if CONFIGURATION_DATA[CONFIGURATION_DEV] and CONFIGURATION_DATA[CONFIGURATION_DEV].get('log_debug'):
            #         log_body = {**body, 'password': '********'}
            #         logger.warning(f"Login {LOGIN_URL}, headers {headers} body {log_body}")
            # except:
            #     logger.exception('logging issue')
            response = requests.post(LOGIN_URL, headers=headers, json=body)
        except:
            # logger.exception(f'Fail to request login server')
            msg = build_message(function_name='login_api_post', step_purpose='call BE login api')
            ELSALog().critical(msg, extra={'message': 'exception on api call'})
            return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)

        if response.status_code == 200:
            try:
                res = json.loads(response.text)
                session_token = res['session']
                external_id = res['profile']['external_id']
                self.set_user({'id': external_id})
                user_email = email
                if res['profile'].get('email'):
                    user_email = res['profile']['email']
                elif request_type == 'fb_login' or request_type == 'apple_login':
                    user = None
                    try:
                        user = self._get_elsa_user_by_id(external_id)
                    except:
                        msg = build_message(function_name='login_api_post', step_purpose='get user by id')
                        ELSALog().critical(msg, extra={'message': 'Exception', 'external_id': external_id})
                    if user and user.get('email'):
                        user_email = user['email']
                        res['profile']['email'] = user_email
                    if user and user.get('organizations') and not res['profile'].get('organizations'):
                        res['profile']['organizations'] = user['organizations']
                if not user_email:
                    msg = build_message(function_name='login_api_post', step_purpose='get user email')
                    ELSALog().warning(msg, extra={'message': 'No available email', 'external_id': external_id})
                    logger.warning(f'No available email: {external_id}')
                else:
                    self.set_user({'email': user_email, 'id': external_id})
                # check if voucher exists in hidden field
                if session_token.strip() == '':
                    # logger.warning('Login return empty session')
                    msg = build_message(function_name='login_api_post', step_purpose='check session token')
                    ELSALog().critical(msg, extra={'message': 'Empty session_token'})
                    return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)
                return HttpResponse(json.dumps(
                    {'msg': 'Welcome to Elsa!', 'server': server, 'session_token': session_token, 'profile': res['profile'],
                     'user_id': external_id, 'user_email': user_email}), content_type='application/json', status=201)
            except:
                msg = build_message(function_name='login_api_post',
                                    step_purpose='handle BE API 200 response')
                ELSALog().critical(msg, extra={'message': 'Exception'}, slack=True)
                return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)
        elif response.status_code == 403:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().warning(msg, extra={
                'status_code': response.status_code,
                'text': 'Sorry, you have been blocked',
                request_type: request_type
            })
            return HttpResponse(json.dumps({'msg': 'blocked'}), content_type='application/json', status=403)
        elif response.status_code == 441:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            if request_type == 'apple_signup' or request_type == "apple_login":
                _error = ugettext(
                    'The email of this Apple account is already registered. Please sign in with the email account, or use a different Apple account.')
            elif request_type == 'google_signup' or request_type == "google_login":
                _error = ugettext(
                    'The email of this Google account is already registered. Please sign in with the email account, or use a different Google account.')
            elif request_type == 'fb_signup' or request_type == "fb_login":
                _error = ugettext(
                    'The email of this Facebook account is already registered. Please sign in with the email account, or use a different Facebook account.')
            else:
                _error = ugettext(
                    'The email of this account is already registered. Please sign in with the email, or use a different account.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif response.status_code == 442:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext('This email address is already linked to a Facebook account. Please login via Facebook.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif response.status_code == 443:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext('This email address is already linked to a Google account. Please login via Google.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif response.status_code == 444:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext("This email address is already linked to a Apple account. Please login via Apple.")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif response.status_code == 422:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext(
                "Password must contain at least 8 characters, at least one uppercase character and at least one number or one special character @!&#34;#$&#37;&'()*+,-./:;<=>?")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif response.status_code == 404:
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            if not request_type or request_type == 'login':
                _error = ugettext("Wrong email or password")
            else:
                _error = ugettext("This account does not exist.")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)
        elif 500 <= response.status_code < 600:  # 5xx
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().warning(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            backend_notification(LOGIN_URL, response.status_code, message=response.text)
            return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)

        else:  # unknown cases
            # logger.warning(f'login {response.status_code}  {response.text}')
            msg = build_message(function_name='login_api_post', step_purpose='check BE API response')
            ELSALog().warning(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            try:
                notify_stakeholder(settings.LOG_SLACK_WEBHOOK_URL, 'login api',
                                   f'login {response.status_code}  {response.text}', False)
            except:
                pass
            _error = ugettext('Something goes wrong. Please try again.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)

    @staticmethod
    def _get_elsa_user_by_id(external_id):
        s = Session()
        payload = {"id": [external_id], "ts": int(time.time())}
        if settings.ELSA_STAGE in ('development', 'staging'):
            url = settings.STAGING_URL + '/i/api/2/customers'
        else:
            url = settings.PRODUCTION_URL + '/i/api/2/customers'
        raw = Request(method="GET", url=url, params=payload)
        cooked = s.prepare_request(raw)
        url_parts = urlparse(cooked.url)
        data = url_parts.query
        cooked.headers["ELSA_SIGNATURE"] = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                                                    data.encode("UTF-8"), hashlib.sha256).hexdigest()
        cooked.headers["ELSA_ACCESS"] = settings.VOUCHER_ELSA_ACCESS
        rsp = s.send(cooked)
        rsp.raise_for_status()
        # Extract the user info.
        customers = rsp.json().get("customers")
        if not customers:
            return None
        return customers[0]


@create_log_context_decorator_for_class(scope='login', logger=__name__, slack_channel='server')
class SignUp(LoginView):

    def post(self, request):
        try:
            data = json.loads(request.body.decode('utf-8'))
        except:
            # logger.exception(f'signup api - request.body: {request.body}')
            json_resp = {
                "success": False,
                "error_code": "INVALID_DATA",
                "msg": "Invalid data. Please try to signup again!"
            }
            msg = build_message(function_name='signup_api_post', step_purpose='parsing data')
            ELSALog().warning(msg, extra={'request data': request.body})
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        if 'lang' in data:
            set_lang(request, data['lang'])
        else:
            set_lang(request, self.lang)
        # form params
        username = data.get('username', '')
        email = data.get('email', '')
        password = data.get('password')
        finish_onboard = data.get('finish_onboard', False)
        facebook_token = data.get('facebook_token', '')
        apple_token = data.get('apple_code', '')
        google_access_token = data.get('google_access_token', '')
        google_id_token = data.get('google_id_token', '')
        server = data.get('server', '')
        request_type = data.get('type')

        user_ip = real_ip(request)
        country = get_ip(request)
        if not self.check_capcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

        # change urls and tokens there's a server params in url
        if settings.ELSA_STAGE in ('development', 'staging'):
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        if data.get('login_url'):
            LOGIN_URL = data.get('login_url')
            headers = {}
        if data.get('signup_url'):
            SIGNUP_URL = data.get('signup_url')
            headers = {}
        else:
            headers = {"x-access-token": TOKEN,
                    "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        # check if it is a fb signup
        if request_type == "fb_signup" or request_type == "fb_login":
            if not facebook_token:
                msg = build_message(function_name='signup_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to signup with facebook, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {"facebook_token": facebook_token,
                    "finish_onboard": finish_onboard}
        elif request_type == 'apple_signup' or request_type == "apple_login":
            if not apple_token:
                msg = build_message(function_name='signup_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to signup with apple, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {
                'apple_token': apple_token,
                'apple_client_id': 'com.elsaspeak.speechanalyzer',
                'email': email,
                "finish_onboard": finish_onboard
            }
        elif request_type == 'google_signup' or request_type == "google_login":
            if not google_id_token or not email:
                msg = build_message(function_name='signup_api_post',
                                    step_purpose=f'Check {request_type} token',
                                    message='missing token')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing token', 'email': email})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Fail to signup with google, please try again!')}),
                    content_type='application/json',
                    status=400
                )
            body = {
                'google_token': google_id_token,
                'email': email,
                "google_client_id": "111373558431945137776",
                "finish_onboard": finish_onboard
            }
        else:
            if not email or not password:
                msg = build_message(function_name='signup_api_post',
                                    step_purpose=f'Check email password',
                                    message='missing email/password')
                ELSALog().warning(msg, extra={'request_type': request_type, 'message': 'missing email/password'})
                return HttpResponse(
                    json.dumps({'msg': ugettext('Missing email or password')}),
                    content_type='application/json',
                    status=400
                )
            body = {"email": email, "password": password,
                    "finish_onboard": finish_onboard, "username": username}
        try:
            # if CONFIGURATION_DATA[CONFIGURATION_DEV] and CONFIGURATION_DATA[CONFIGURATION_DEV].get('log_debug'):
            #     log_body = {**body, 'password': '********'}
            #     logger.warning(f"Signup {SIGNUP_URL}, headers {headers} body {log_body}")

            response = requests.post(SIGNUP_URL, headers=headers, json=body)
        except:
            msg = build_message(function_name='signup_api_post', step_purpose='call BE login api')
            ELSALog().critical(msg, extra={'message': 'exception on api call'})
            return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)
        # print(f"Signup {SIGNUP_URL}, {headers} response:  {response.status_code}, {response.text}")
        # https://elsacorp.atlassian.net/browse/PLAT-1094
        user_email = email
        if response.status_code == 201 or response.status_code in (200, 204):
            # sign users in after they have successfully signed up
            if len(response.text) > 0 and 'session' in response.json() and 'profile' in response.json():
                res = json.loads(response.text)
                session_token = res['session']
                if session_token.strip() == '':
                    msg = build_message(function_name='signup_api_post', step_purpose='check session token')
                    ELSALog().critical(msg, extra={'message': 'Empty session_token'})
                    return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)
                external_id = res['profile']['external_id']
                if not user_email:
                    user_email = res['profile'].get('email', '')
            else:
                try:
                    login_response = requests.post(
                        LOGIN_URL, headers=headers, json=body)
                except:
                    msg = build_message(function_name='signup_api_post ', step_purpose='call BE login api')
                    ELSALog().warning(msg, extra={'headers': headers, 'body': body, 'login_url': LOGIN_URL})
                    return HttpResponse(json.dumps({'msg': 'Your account was created. Please login to continue!'}),
                                        content_type='application/json', status=201)
                if login_response.status_code == 200:
                    res = json.loads(login_response.text)
                    session_token = res['session']
                    external_id = res['profile']['external_id']
                    if not user_email:
                        user_email = res['profile'].get('email', '')
                else:
                    return HttpResponse(json.dumps({'msg': 'Your account was created. Please login to continue!'}),
                                        content_type='application/json', status=201)
            self.set_user({'id': external_id})
            if not user_email:
                user = None
                try:
                    user = self._get_elsa_user_by_id(external_id)
                except:
                    msg = build_message(function_name='signup_api_post', step_purpose='get user by id')
                    ELSALog().critical(msg, extra={'message': 'Exception', 'external_id': external_id})
                if user and user['email']:
                    user_email = user['email']
            if not user_email:
                msg = build_message(function_name='signup_api_post', step_purpose='get user email')
                ELSALog().warning(msg, extra={'message': 'No available email', 'external_id': external_id})
                logger.warning(f'No available email: {external_id}')
            else:
                self.set_user({'email': user_email, 'id': external_id})
            # get session token to pass to voucher
            return HttpResponse(
                json.dumps({'msg': 'Welcome to Elsa!', 'server': server, 'session_token': session_token,
                            'user_id': external_id, 'user_email': user_email}),
                content_type='application/json',
                status=201
            )
        elif response.status_code == 403:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().warning(msg, extra={
                'status_code': response.status_code,
                'text': 'Sorry, you have been blocked',
                request_type: request_type
            })
            return HttpResponse(json.dumps({'msg': 'blocked'}), content_type='application/json', status=403)
        elif response.status_code == 409:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext(
                'There is an ELSA account with the same email address. Please log in or use a different account.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=409)
        elif response.status_code == 441:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            if request_type == 'apple_signup' or request_type == "apple_login":
                _error = ugettext(
                    'The email of this Apple account is already registered. Please sign in with the email account, or use a different Apple account.')
            elif request_type == 'google_signup' or request_type == "google_login":
                _error = ugettext(
                    'The email of this Google account is already registered. Please sign in with the email account, or use a different Google account.')
            elif request_type == 'fb_signup' or request_type == "fb_login":
                _error = ugettext(
                    'The email of this Facebook account is already registered. Please sign in with the email account, or use a different Facebook account.')
            else:
                _error = ugettext(
                    'The email of this account is already registered. Please sign in with the email, or use a different account.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=441)
        elif response.status_code == 442:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext('This email address is already linked to a Facebook account. Please login via Facebook.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=442)
        elif response.status_code == 443:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext('This email address is already linked to a Google account. Please login via Google.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=443)
        elif response.status_code == 444:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext("This email address is already linked to a Apple account. Please login via Apple.")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=444)
        elif response.status_code == 422:
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            _error = ugettext(
                "Password must contain at least 8 characters, at least one uppercase character and at least one number or one special character @!&#34;#$&#37;&'()*+,-./:;<=>?")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=422)
        elif 500 <= response.status_code < 600:  # 5xx
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            backend_notification(SIGNUP_URL, response.status_code, message=response.text)
            return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)
        else:  # unknown cases
            msg = build_message(function_name='signup_api_post', step_purpose='check BE API response')
            ELSALog().debug(msg, extra={
                'status_code': response.status_code,
                'text': response.text,
                request_type: request_type
            })
            try:
                notify_stakeholder(settings.LOG_SLACK_WEBHOOK_URL, 'Signup api',
                                   f'Signup {response.status_code}  {response.text}', False)
            except:
                pass
            try:
                _error = response.json()['message']
            except:
                if request_type == 'fb_login' or request_type == "fb_signup" or request_type == "apple_login" or request_type == 'apple_signup' or request_type == "google_login" or request_type == 'google_signup':
                    _error = ugettext('Something goes wrong. Please try again.')
                else:
                    _error = ugettext('Something goes wrong. Please try again.')
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)


class ProfileView(View):
    def patch(self, request):
        # form params
        data = json.loads(request.body.decode('utf-8'))
        native_language = data['native_language']
        self_proficiency = data['self_proficiency']
        learning_purpose = data['learning_purpose']
        learning_commitment = data['learning_commitment']
        # finish_onboard = data['finish_onboard']
        appsflyer = data['appsflyer']
        TOKEN = data['session_token']

        headers = {
            "x-session-token": TOKEN,
        }

        if settings.ELSA_STAGE in ('development', 'staging'):
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
        else:
            SIGNUP_URL = settings.SIGNUP_URL

        body = {
            "native_language": native_language,
            "self_proficiency": int(self_proficiency),
            "learning_purpose": learning_purpose,
            "learning_commitment": int(learning_commitment),
            "finish_onboard": False,
            "appsflyer_web_bundle_user_id": appsflyer,
            "finish_onboard_on_web": True
        }

        try:
            response = requests.patch(SIGNUP_URL, headers=headers, json=body)
        except:
            logger.warning(f'Fail to update profile server: {headers} {body}')
            return HttpResponse(json.dumps({'msg': sorry_message}), content_type='application/json', status=501)

        if response.status_code == 202:
            return HttpResponse(json.dumps({'msg': 'The user account is being updated.'}),
                                content_type='application/json', status=201)
        elif response.status_code == 401:
            return HttpResponse(json.dumps({'msg': 'A valid session_token required.'}), content_type='application/json',
                                status=401)
        else:
            _error = ugettext('User update failed.')
            logger.warning(f"User update failed: {headers} {body} {response.text}")
            return HttpResponse(json.dumps({'msg': _error}), content_type='application/json', status=400)


class GetUserByEmail(View):
    def get(self, request):
        email = request.GET.get('email')
        s = Session()
        payload = {"email": [email], "ts": int(time.time())}
        if settings.ELSA_STAGE in ('development', 'staging'):
            url = settings.STAGING_URL + '/i/api/2/customers'
        else:
            url = settings.PRODUCTION_URL + '/i/api/2/customers'
        raw = Request(method="GET", url=url, params=payload)
        cooked = s.prepare_request(raw)
        url_parts = urlparse(cooked.url)
        data = url_parts.query
        cooked.headers["ELSA_SIGNATURE"] = hmac.new(settings.VOUCHER_SECRET_KEY.encode(),
                                                    data.encode("UTF-8"), hashlib.sha256).hexdigest()
        cooked.headers["ELSA_ACCESS"] = settings.VOUCHER_ELSA_ACCESS
        rsp = s.send(cooked)
        if rsp.status_code != 200:
            logger.warning("Error when getting user information: %s", rsp.text)
            return HttpResponse(json.dumps({'is_ELSA_user': False}), content_type='application/json', status=400)
        # Extract the user info
        customers = rsp.json().get("customers")
        if not customers:
            return HttpResponse(json.dumps({'is_ELSA_user': False}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'is_ELSA_user': True}), content_type='application/json', status=200)
