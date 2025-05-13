import json

from django.http import HttpResponse
from django.views import View

from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message
from api.models import ElsaModel


class TestModel(ElsaModel):
    @classmethod
    def new(cls, **kwargs):
        return cls._new([], **kwargs)

    @classmethod
    def get_last(cls):
        try:
            return cls.objects.latest('created').data
        except:
            return None


def aff_test(request):
    print('----------------- OK ---------------')
    data = {
        **request.GET.dict(),
        **request.POST.dict(),
    }
    TestModel.new(**data)
    return HttpResponse(content='OK', content_type='application/json', status=405)


class TestAjax(View):
    def post(self, request):
        return HttpResponse(json.dumps({'msg': 'blocked'}), content_type='application/json', status=403)


@create_log_context_decorator_for_class(scope='api', logger=__name__, slack_channel='server')
class Error(View):
    def get(self, request):
        self.set_user({'email': 'hung.vu@elsanow.io', 'id': 'hung.vu', 'username': 'hung vu'})
        try:
            division_by_zero = 1 / 0
        except Exception as e:
            extra_info = {
                'anything': 'useful'
            }
            msg = build_message(function_name='division_by_zero', step_purpose='test exception',
                                message='it may be a typo error')
            ELSALog().critical(msg, extra=extra_info, slack=True, db=False, exp=e)
