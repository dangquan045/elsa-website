from django.http import HttpResponse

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