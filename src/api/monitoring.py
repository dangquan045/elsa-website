from django.http import JsonResponse
from django.views import View

from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableAPI(View):
    def available(self):
        return JsonResponse('OK')

    def get(self, request):
        self.set_user({'username': 'webteam@elsanow.io'})
        try:
            return self.available()
        except Exception as e:
            extra_info = {
                'purpose': 'Check django server availability'
            }
            # Move json context to decorator, call it extra data here
            msg = build_message('critical', function_name='django server available', step_purpose='response')
            ELSALog().critical(msg, extra=extra_info, slack=True, db=False, exp=e)


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableDatabase(AvailableAPI):
    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableRedis(AvailableAPI):
    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableSMS(AvailableAPI):
    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableCRM(AvailableAPI):
    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailableCatalogAPI(AvailableAPI):
    def available(self):
        return JsonResponse('OK')


@create_log_context_decorator_for_class(scope='availability', logger=__name__, slack_channel='server')
class AvailablePaymentPriceAPI(AvailableAPI):
    def available(self):
        return JsonResponse('OK')