import logging
from django.utils.deprecation import MiddlewareMixin
logger = logging.getLogger('logdna')

# The default meta precedence order
IPWARE_META_PRECEDENCE_ORDER = (
 'HTTP_X_FORWARDED_FOR',  # <client>, <proxy1>, <proxy2>
 'REMOTE_ADDR',
)


def real_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    logger.info(f'HTTP_X_FORWARDED_FOR {x_forwarded_for}, '
                f'REMOTE_ADDR {request.META.get("REMOTE_ADDR")}  '
                f'HTTP_CF_CONNECTING_IP {request.META.get("HTTP_CF_CONNECTING_IP")}'
                f'RAW_URI: {request.META.get("RAW_URI")}')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class ReverseProxy(MiddlewareMixin):
    def process_request(self, request):
        request.META['REMOTE_ADDR'] = real_ip(request)
