import re
import logging
from django.utils.deprecation import MiddlewareMixin
logger = logging.getLogger(__name__)

# The default meta precedence order
IPWARE_META_PRECEDENCE_ORDER = (
 'HTTP_X_FORWARDED_FOR',  # <client>, <proxy1>, <proxy2>
 'REMOTE_ADDR',
)

SENSITIVE_URLS = [
    '/app/login',
    '/api/login',
    '/login',
    '/app/signup',
    '/api/signup',
    '/signup',
    '/app/account',
    '/account',
    '/app/reset-password',
    '/reset-password',
]

SKIP_LOG_URLS = [
    '/api/proxy/pronounce/',
    '/api/affwefaascs.js',
    None
]


def real_ip(request, log=False):
    try:
        if log and request.META.get("RAW_URI") not in SKIP_LOG_URLS:
            # logger.info(f'Header {request.META}')
            request_body = ''
            try:
                request_body = re.sub(r'"password":"[^"]+"', '"password":*****', request.body.decode())
            except:
                logger.exception('log api')
            try:
                get_data = {key: request.GET.get(key) for key in request.GET.dict() if key != 'password'}
                post_data = {key: request.POST.get(key) for key in request.POST.dict() if key != 'password'}
                if request.META.get("PATH_INFO") not in SENSITIVE_URLS:
                    logger.info(f''
                                # f'REMOTE_ADDR {request.META.get("REMOTE_ADDR")}  '
                                f'[RAW_URI: {request.META.get("RAW_URI")}] | '
                                f'[HTTP_CF_CONNECTING_IP {request.META.get("HTTP_CF_CONNECTING_IP")}] | '
                                f'[HTTP_X_FORWARDED_FOR: {request.META.get("HTTP_X_FORWARDED_FOR")}] | '
                                f'[AGENT: {request.META.get("HTTP_USER_AGENT")}] |'
                                f'[Cf-Ipcountry: {request.META.get("HTTP_CF_IPCOUNTRY")}] |'
                                f'[GET: {get_data}] |'
                                f'[POST: {post_data}] |'
                                f'[BODY: {request_body}] |'
                                f'[METHOD: {request.method}]')
                # else:
                #     logger.info(f''
                #                 # f'REMOTE_ADDR {request.META.get("REMOTE_ADDR")}  '
                #                 f'[RAW_URI: {request.META.get("RAW_URI")}] | '
                #                 f'[HTTP_CF_CONNECTING_IP {request.META.get("HTTP_CF_CONNECTING_IP")}] | '
                #                 f'[HTTP_X_FORWARDED_FOR: {request.META.get("HTTP_X_FORWARDED_FOR")}] | '
                #                 f'[AGENT: {request.META.get("HTTP_USER_AGENT")}] |'
                #                 f'[Cf-Ipcountry: {request.META.get("HTTP_CF_IPCOUNTRY")}] |'
                #                 f'[GET: {get_data}] |'
                #                 f'[POST: {post_data}] |'
                #                 f'[METHOD: {request.method}]')
            except:
                logger.exception('log api')
                # logger.info(f'[RAW_URI: {request.META.get("RAW_URI")}] | '
                #             f'[HTTP_CF_CONNECTING_IP {request.META.get("HTTP_CF_CONNECTING_IP")}] | '
                #             f'[HTTP_X_FORWARDED_FOR: {request.META.get("HTTP_X_FORWARDED_FOR")}] | '
                #             f'[AGENT: {request.META.get("HTTP_USER_AGENT")}] |'
                #             f'[Cf-Ipcountry: {request.META.get("HTTP_CF_IPCOUNTRY")}]')
        if 'HTTP_CF_CONNECTING_IP' in request.META:
            return request.META.get('HTTP_CF_CONNECTING_IP')
        elif 'HTTP_X_FORWARDED_FOR' in request.META:
            # Determine the client address from the last trusted IP in the
            # HTTP_X_FORWARDED_FOR header.
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')
    except:
        logger.exception('real_ip')
    return request.META.get('REMOTE_ADDR')


class ReverseProxy(MiddlewareMixin):
    def process_request(self, request):
        try:
            request.META['REMOTE_ADDR'] = real_ip(request, log=True)
        except:
            logger.exception('process_request')
