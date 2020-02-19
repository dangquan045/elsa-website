from ipware import get_client_ip
from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


# The default meta precedence order
IPWARE_META_PRECEDENCE_ORDER = (
 'HTTP_X_FORWARDED_FOR', 'X_FORWARDED_FOR',  # <client>, <proxy1>, <proxy2>
 'HTTP_CLIENT_IP',
 'HTTP_X_REAL_IP',
 'HTTP_X_FORWARDED',
 'HTTP_X_CLUSTER_CLIENT_IP',
 'HTTP_FORWARDED_FOR',
 'HTTP_FORWARDED',
 'HTTP_VIA',
 'REMOTE_ADDR',
)


def real_ip(request):
    extra_info = {}
    if IPWARE_META_PRECEDENCE_ORDER:
        extra_info['request_header_order'] = IPWARE_META_PRECEDENCE_ORDER
    if settings.PROXY_TRUSTED_IPS:
        extra_info['proxy_trusted_ips'] = settings.PROXY_TRUSTED_IPS
    if settings.PROXY_COUNT:
        extra_info['proxy_count'] = settings.PROXY_COUNT

    client_ip, _ = get_client_ip(request, **extra_info)
    return client_ip


class ReverseProxy(MiddlewareMixin):
    def process_request(self, request):
        request.META['REMOTE_ADDR'] = real_ip(request)