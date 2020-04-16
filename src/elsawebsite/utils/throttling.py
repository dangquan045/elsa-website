import logging
from django.utils.deprecation import MiddlewareMixin
logger = logging.getLogger('logdna')

# The default meta precedence order
IPWARE_META_PRECEDENCE_ORDER = (
 'HTTP_X_FORWARDED_FOR',  # <client>, <proxy1>, <proxy2>
 'REMOTE_ADDR',
)


def real_ip(request, log=False):
    if log:
        logger.info(f''
                    # f'REMOTE_ADDR {request.META.get("REMOTE_ADDR")}  '
                    f'[RAW_URI: {request.META.get("RAW_URI")}] | '
                    f'[HTTP_CF_CONNECTING_IP {request.META.get("HTTP_CF_CONNECTING_IP")}] | '
                    f'[HTTP_X_FORWARDED_FOR: {request.META.get("HTTP_X_FORWARDED_FOR")}] | '
                    f'[AGENT: {request.META.get("HTTP_USER_AGENT")}] |'
                    f'[Cf-Ipcountry: {request.META.get("HTTP_CF_IPCOUNTRY")}]')
    if 'HTTP_CF_CONNECTING_IP' in request.META:
        return request.META.get('HTTP_CF_CONNECTING_IP')
    elif 'HTTP_X_FORWARDED_FOR' in request.META:
        # Determine the client address from the last trusted IP in the
        # HTTP_X_FORWARDED_FOR header.
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
    return request.META.get('REMOTE_ADDR')


class ReverseProxy(MiddlewareMixin):
    def process_request(self, request):
        request.META['REMOTE_ADDR'] = real_ip(request, log=True)
