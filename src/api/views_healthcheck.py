from django.http import JsonResponse
from django.views import View

from configuration.models import Configuration
from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message
from elsawebsite.utils.redis import mem_cache


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableAPI(View):
    message = 'checking django server availability'

    def available(self):
        return JsonResponse('OK')

    def get(self, request):
        self.set_user({'username': 'webteam@elsanow.io'})
        try:
            return self.available()
        except:
            extra_info = {
                'issue': 'exception'
            }
            ELSALog().critical(self.message, extra=extra_info, slack=True, db=False)
            return JsonResponse('Exception')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableDatabase(AvailableAPI):
    message = 'checking django server database availability'

    def available(self):
        data = Configuration.objects.get(id=2)
        return JsonResponse(data)


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableRedis(AvailableAPI):
    message = 'checking database availability'

    def available(self):
        if mem_cache.get("is_redis_available") != 'yes':
            mem_cache.set('is_redis_available', 'yes')
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableSMS(AvailableAPI):
    message = 'checking sms server database availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableCRM(AvailableAPI):
    message = 'checking crm availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableCatalogAPI(AvailableAPI):
    message = 'checking catalog api availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailablePaymentPriceAPI(AvailableAPI):
    message = 'checking payment server availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableVoucherAPI(AvailableAPI):
    message = 'checking voucher api availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableInfluencerAPI(AvailableAPI):
    message = 'checking influencer system availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableGrowthAPI(AvailableAPI):
    message = 'checking growth system availability'

    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableHubspotAPI(AvailableAPI):
    message = 'checking hubspot availability'

    def available(self):
        return JsonResponse('OK')
