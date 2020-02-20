from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


# The default meta precedence order
IPWARE_META_PRECEDENCE_ORDER = (
 'HTTP_X_FORWARDED_FOR',  # <client>, <proxy1>, <proxy2>
 'REMOTE_ADDR',
)


def real_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


class ReverseProxy(MiddlewareMixin):
    def process_request(self, request):
        request.META['REMOTE_ADDR'] = real_ip(request)
