import hashlib
import hmac
import json
import logging
import time
from datetime import datetime, timezone, timedelta, tzinfo
import uuid
import csv
from io import StringIO
from json import JSONDecodeError
from api.models_api_client import get_client, add_new_user_licenses, APIClientUser, scenarios
import requests
from django.http import HttpResponse, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View

from elsawebsite.utils.be_api import call_be_api, call_ai_tutor_api
from elsawebsite.utils.s3 import get_cache_string, increase_1, set_cache_string, set_cache_json, get_cache_json, \
    increase_1_json, upload_to_s3
from ratelimit.decorators import ratelimit

from django.conf import settings
from elsawebsite.utils.encrypt import api_client_key_decrypt
from elsawebsite.utils.throttling import real_ip
from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message

logger = logging.getLogger(__name__)
CACHED_CLIENTS = {}


def signature(message, secret):
    signed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return signed


@create_log_context_decorator_for_class(scope='api_client', logger=__name__, slack_channel='server')
class Auth(View):
    """API to check if a request from an API client is valid.
        Method: POST
        Form-Data:
            client_id: string, the id assigned for the client
            user_id: string, the userId set by the client (it is not ELSA user)
            timestamp: string, current timestamp
            signature: A hash string created by hashing the json object of above 3 params.
                The code is used for hashing described below:
                ```
                    >>> import hashlib, hmac, json
                    >>> secret = "AtgoJHxyRPC2IaAXFsUpDoCg7bXttW430X3JIUbIRrU="
                    >>> message = json.dumps({
                    ...     "client_id": "Linguatec",
                    ...     "user_id": "hung001",
                    ...     "timestamp": "1712653752"
                    ... })
                    >>> print(hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest())
                    'a61431c75d105b6c46d85b4cb8a0985400f16ab9848c1fdd7f2a12ff05f24dce'
                ```
        Curl example:
            ```
                curl --location --request POST 'https://web-stag.elsanow.co/api/client/auth' \
                --form 'client_id="Linguatec"' \
                --form 'user_id="hung001"' \
                --form 'timestamp="1712653752"' \
                --form 'signature="a61431c75d105b6c46d85b4cb8a0985400f16ab9848c1fdd7f2a12ff05f24dce"'
            ```
    """
    captcha = False
    authen = True
    author = False
    redis_ttl = 25
    concurrent_playing = 1
    use_cookie = True
    use_cookie_session = False

    def get_token(self, device_id=None):
        # TODO: dynamic API endpoint for each client
        url_path = "/api/v1/i/account/linguatec-elsa-ai-experience"
        body = {
            "device_id": device_id or str(uuid.uuid4()).replace('-', '')[:16],
            "ts": int(time.time()) + 60
        }
        return call_be_api(url_path, body, method='post').get('session')

    def response(self, **kwargs):
        return JsonResponse({"success": True, 'status': 'authenticated'})

    @method_decorator(ratelimit(key='ip', rate=settings.DEFAULT_LIMIT_RATE, method='POST', block=True))
    def post(self, request):
        try:
            if not self.check_captcha(request):
                json_resp = {
                    "success": False,
                    "error_code": "INVALID_CAPTCHA",
                    "msg": "Invalid captcha"
                }
                return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)

            payload = request.POST.dict()
            client_id = payload.get('client_id')
            user_id = payload.get('user_id')
            client = None
            game_count = 1  # per week
            if self.authen:
                client = self.get_cache_client(client_id)
                # authentication
                key = client.get('api_key')
                is_valid_client = self.authentication(payload, key)
                if not is_valid_client:
                    json_resp = {
                        "success": False,
                        "error_code": "INVALID_CLIENT",
                        "msg": "Invalid client request"
                    }
                    return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
            if self.author:
                if client is None or client.get('cache'):
                    client = self.get_client(client_id)
                # authorization
                total_licences = client.get('licences', 0)
                used_licences = client.get('used_licences', 0)
                user = self.get_user(client_id, user_id)
                is_new_user = user is None
                if is_new_user:
                    if used_licences >= total_licences:
                        json_resp = {
                            "success": False,
                            "error_code": "OUT_OF_SLOT",
                            "msg": "Unavailable"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    # update_use_licences
                    add_new_user_licenses(client_id, user_id)
                else:
                    is_active_user = user.get('active')
                    if not is_active_user:
                        json_resp = {
                            "success": False,
                            "error_code": "INACTIVE_USER",
                            "msg": "Your account has been deactivated"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    # is_playing_user = user.get('playing') > 0
                    is_playing_user = self.check_redis_concurrent_playing(client_id, user_id)
                    if is_playing_user:
                        json_resp = {
                            "success": False,
                            "error_code": "LIMITED_ACTIVE_SESSION",
                            "msg": "You can not play on two devices at the same time"
                        }
                        return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                    else:
                        no_week_games = client.get('data', {}).get('no_week_games', 3)
                        reset_utc_time = client.get('data', {}).get('reset_utc_time', '')
                        if self.use_cookie and not self.check_cookie(request, no_week_games):
                            json_resp = {
                                "success": False,
                                "error_code": "LIMITED_NUMBER_OF_GAME",
                                "msg": f"You already played all of {no_week_games} allow games per week",
                            }
                            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
                        game_count = self.check_redis_obj(client_id, user_id, no_week_games, reset_utc_time)
                        if game_count > no_week_games:
                            json_resp = {
                                "success": False,
                                "error_code": "LIMITED_NUMBER_OF_GAME",
                                "msg": f"You already played all of {no_week_games} allow games per week",
                            }
                            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=400)
            return self.response(request=request, client_id=client_id, user_id=user_id, game_count=game_count)
        except Exception as e:
            msg = build_message(function_name='api_client_post', step_purpose='Authentication')
            ELSALog().critical(msg, exp=e)
            json_resp = {
                "success": False,
                "error_code": "SERVER_ERROR",
                "msg": "server error"
            }
            return HttpResponse(json.dumps(json_resp), content_type='application/json', status=500)

    def string2seconds(self, reset_utc_time):
        try:
            # Parse the day and time
            day, time_part = reset_utc_time.split(' ', 1)
            pt = datetime.strptime(time_part, '%H:%M:%S')

            # Convert day to the corresponding number of days from Sunday
            day_mapping = {'Monday': 0, 'Tuesday': 1, 'Wednesday': 2, 'Thursday': 3, 'Friday': 4, 'Saturday': 5,
                           'Sunday': 6}
            day_number = day_mapping.get(day, 0)

            # Calculate the total seconds
            total_seconds = pt.second + pt.minute * 60 + pt.hour * 3600 + day_number * 24 * 3600

            return total_seconds
        except Exception as e:
            msg = build_message(function_name='string2seconds', step_purpose='Authorization', reset_utc_time=reset_utc_time)
            ELSALog().critical(msg, exp=e)
            return 0

    def get_user(self, client_id, user_id):
        return APIClientUser.get_client_user(client_id, user_id)
    

    def set_user_playing(self, client_id, user_id):
        APIClientUser.count_playing(client_id, user_id)

    def get_client(self, client_id):
        """ Save database client to memory to quick access later
        """
        tmp = get_client(client_id)
        if tmp:
            CACHED_CLIENTS[client_id] = tmp
            # Mark the data as cached data, not refresh data
            CACHED_CLIENTS[client_id]['cache'] = True
        return tmp

    def get_cache_client(self, client_id):
        global CACHED_CLIENTS
        if client_id in CACHED_CLIENTS:
            return CACHED_CLIENTS[client_id]
        else:
            return get_client(client_id)

    def authentication(self, payload, token):
        # signature == HASH(client id, timestamp, user id)
        tmp = {k: payload[k] for k in payload if k != 'signature'}
        secret = api_client_key_decrypt(token)
        checked_signature = signature(json.dumps(tmp), secret)
        if checked_signature != payload.get('signature'):
            return False
        return True

    def _redis_key_concurrent_playing(self, client_id, user_id):
        return f'{client_id}_$_{user_id}_concurrent_playing'
    
    def check_redis_concurrent_playing(self, client_id, user_id):
        return self.check_limit_count(self._redis_key_concurrent_playing(client_id, user_id), self.concurrent_playing)
        
    def check_limit_count(self, key, limit):
        try:
            _count = int(get_cache_string(key) or 0)
            if _count >= limit:
                return True
            return False
        except Exception as e:
            msg = build_message(function_name='check_limit_count', step_purpose='Authorization')
            ELSALog().critical(msg, exp=e)
            return False

    def update_limit_count(self, key, ttl):
        try:
            _count = get_cache_string(key)
            if _count:
                increase_1(key)
            else:
                set_cache_string(key, 1, ttl=ttl)
        except Exception as e:
            msg = build_message(function_name='update_limit_count', step_purpose='Authorization')
            ELSALog().critical(msg, exp=e)

    def set_redis_concurrent_playing(self, client_id, user_id):
        self.update_limit_count(self._redis_key_concurrent_playing(client_id, user_id), self.redis_ttl)

    def _redis_key_obj(self, client_id, user_id):
        return f'{client_id}_$_{user_id}_obj'

    def check_redis_obj(self, client_id, user_id, no_week_games, reset_utc_time):
        if reset_utc_time:
            reset_utc_week_seconds = self.string2seconds(reset_utc_time)
        else:
            reset_utc_week_seconds = 0
        # Check number of games user already play in current weal
        key = self._redis_key_obj(client_id, user_id)
        utc_now = datetime.utcnow() - timedelta(seconds=reset_utc_week_seconds)
        isocalendar = utc_now.isocalendar()
        try:
            obj = get_cache_json(key)
            if not obj:
                return 1
            previous_game_time = datetime.fromtimestamp(float(obj.get('utc_now'))) - timedelta(seconds=reset_utc_week_seconds)
            if previous_game_time.isocalendar()[1] < isocalendar[1]:
                # new week and (> Monday or (Monday and time > reset_utc_time))
                return 1
            return int(obj.get('count', 0)) + 1
        except Exception as e:
            msg = build_message(function_name='check_redis_obj', step_purpose='Authorization')
            ELSALog().critical(msg, exp=e)
            return no_week_games + 1

    def set_redis_obj(self, client_id, user_id, game_count):
        key = self._redis_key_obj(client_id, user_id)
        try:
            if game_count == 1:
                utc_now = datetime.utcnow()  # naive UTC time (no timezone info)
                # Note: datetime.now() and datetime.now(tz=timezone.utc) have same timestamp
                # Note: These are equivalent:
                # datetime.utcnow(),
                # datetime.utcfromtimestamp(datetime.utcnow().replace(tzinfo=timezone.utc).timestamp()),
                # datetime.utcfromtimestamp(datetime.now(tzinfo=timezone.utc).timestamp()),
                # datetime.utcfromtimestamp(datetime.now().timestamp()),
                # datetime.fromtimestamp(datetime.utcnow().timestamp())
                # utc_time = utc_now.strftime('%H:%M:%S')
                set_cache_json(key, {
                    'utc_now': utc_now.timestamp(),
                    # 'utc_time': utc_time,
                    # 'isocalendar': utc_now.isocalendar(),
                    'count': game_count
                })
            else:
                increase_1_json(key, 'count')
        except Exception as e:
            msg = build_message(function_name='set_redis_obj', step_purpose='Authorization')
            ELSALog().critical(msg, exp=e)

    @staticmethod
    def sign(raw_sign):
        secret_key = settings.SECRET_KEY
        h = hmac.new(secret_key.encode(), raw_sign.encode(), hashlib.sha256)
        signature = h.hexdigest()
        return signature

    def create_cookie_session_token(self, client_id, user_id, number):
        payload_data = {
            'client_id': client_id,
            'user_id': user_id,
            'session': self.sign(f'{client_id}__{user_id}__{number}'),
            'number': number
        }
        return payload_data['session']

    def set_cookie(self, request, response, game_count):
        if json.loads(response.getvalue().decode())['success']:
            client_id = request.POST.get('client_id')
            user_id = request.POST.get('user_id')

            response.set_cookie('user_number_ai', game_count, max_age=self.cache_time,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            response.set_cookie('user_id_ai', client_id, max_age=self.cache_time,
                                domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
            if self.check_cookie_session:
                session = self.create_cookie_session_token(client_id, user_id, game_count)
                response.set_cookie('user_session_ai', session, max_age=self.cache_time,
                                    domain=self.domain, httponly=self.httponly, secure=self.secure, samesite=self.samesite)
        return response

    def check_cookie(self, request, no_week_games ):
        client_id = request.POST.get('client_id')
        user_id = request.POST.get('user_id')
        cookie_user_id = request.COOKIES.get('user_id_ai', '')
        user_session_ai = request.COOKIES.get('user_session_ai', '')
        if cookie_user_id == user_id:
            cookie_number = int(request.COOKIES.get('user_number_ai', 0))
            if self.use_cookie_session:
                try:
                    assert self.sign(f'{client_id}_{user_id}_{cookie_number}') == user_session_ai
                except:
                    return False
            if cookie_number > no_week_games:
                return False
        return True

    def check_captcha(self, request):
        if self.captcha:
            user_ip = real_ip(request)
            captcha_url = settings.CAPTCHA_URL
            secret_key = settings.GOOGLE_RECAPTCHA_INVISIBLE_SECRET_KEY
            if request.POST.get('g-recaptcha-version') == '3':
                secret_key = settings.GOOGLE_RECAPTCHA_V3_SECRET_KEY
            values = {
                'secret': secret_key,
                'response': request.POST.get(u'g-recaptcha-response', None),
                'remoteip': user_ip,
            }
            captcha_response = requests.post(captcha_url, params=values)
            result = json.loads(captcha_response.text)
            if not result['success']:
                return False
            if request.POST.get('g-recaptcha-version') == '3':
                # https://developers.google.com/recaptcha/docs/v3#site_verify_response
                score = result['score']
                if score < 0.4:
                    return False
        return True


class Authorization(Auth):
    authen = True
    author = True
    use_cookie = False  # reading redis can save cpu time more than using cookie?

    def response(self, **kwargs):
        game_count = kwargs.get('game_count')
        client_id = kwargs.get('client_id')
        user_id = kwargs.get('user_id')
        self.set_redis_concurrent_playing(client_id, user_id)
        self.set_redis_obj(client_id, user_id, game_count)
        response = JsonResponse({"success": True, 'session_token': self.get_token(device_id=user_id[:16])})
        if self.use_cookie:
            request = kwargs.get('request')
            self.set_cookie(request, response, game_count)
        return response


class Heartbeat(Auth):
    authen = True
    author = False

    def response(self, **kwargs):
        self.set_redis_concurrent_playing(kwargs.get('client_id'), kwargs.get('user_id'))
        # TODO: save db for cronjob log: flag: logged=false
        return JsonResponse({"success": True, 'status': 'checked'})


class Scenarios(Auth):
    def get(self, request):
        # TODO: dynamic scenarios list for each client
        return JsonResponse({"success": True, **scenarios})


class EndConversation(Auth):
    def post(self, request):
        conversation_id = request.POST.get('conversation_id')
        session_token = request.headers.get('x-session-token')
        if not session_token:
            session_token = self.get_token()
        if not conversation_id:
            return HttpResponse({"success": False, "reason": "Missing params"}, 400)
        conversation_log = get_conversation_log(conversation_id, session_token)
        feedback = request.POST.get('feedback') or '{}'
        try:
            feedback_json = json.loads(feedback)
        except:
            logger.exception('EndConversation: get feedback_json')
            feedback_json = {}
        duration = request.POST.get('duration')
        scenario_id = request.POST.get('scenario_id')
        scenario_name = request.POST.get('scenario_name')
        client_start_time = request.POST.get('start_time')
        server_log_time_utc = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        info = [
            ['duration', duration],
            ['scenario_id', scenario_id],
            ['scenario_name', scenario_name],
            ['client_start_time', client_start_time],
            ['server_log_time_utc', server_log_time_utc],
            ['conversation_id', conversation_id]
        ]
        # TODO: update logged=true
        user_id = request.POST.get('user_id')
        client_id = request.POST.get('client_id', 'Linguatec')
        env = settings.ELSA_STAGE
        try:
            folder = f'{env}/{client_id}/{user_id}/{conversation_id.replace("/", "-")}'
            send_csv(f'{folder}/feedback.csv', [
                [key, value] for key, value in feedback_json.items()
            ])
            send_csv(f'{folder}/information.csv', info)
            success = send_csv(f'{folder}/conversation.csv', convert_json_to_csv(conversation_log))
            # TODO: failed job database
            if not success:
                # TODO: save job data to db
                pass

        except Exception as e:
            msg = build_message(function_name='End-Conversation-Logging', step_purpose='save logs to s3')
            ELSALog().critical(msg, exp=e)
        return JsonResponse({"success": True})


def get_conversation_log(conversation_id, session_token):
    api_path = '/get_conversation'
    params = {"conversation_id": conversation_id}
    return call_ai_tutor_api(api_path, session_token, params)


def send_csv(file_name, rows):
    csv_buffer = StringIO()
    csv_writer = csv.writer(csv_buffer)
    for row in rows:
        csv_writer.writerow(row)
    csv_buffer.seek(0)
    bucket = 'website-statics-content'
    return upload_to_s3(bucket, file_name, csv_buffer.getvalue())


def convert_json_to_csv(json_data):
    rows = [["Index", "Role", "Text"]]
    is_actor = False
    for entry in json_data:
        if entry["role"] == "actor":
            is_actor = True
            if entry['prompt'] == 'objectives completion':
                role = None
            else:
                role = entry.get("prompt", "actor")
        elif entry["role"] == "user":
            role = entry["role"]
        elif (
                entry["role"] == "tutor"
                and entry["text"]
                == "Role play completed. Well done! We are computing your feedback."
        ):
            break
        else:
            role = None

        if is_actor and role is not None:
            rows.append([entry["index"], role, entry["text"]])
    return rows
