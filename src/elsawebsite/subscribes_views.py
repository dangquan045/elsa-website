from django.shortcuts import (render)

from .account_views import LoginView
from .landing_views import BaseLandingView
from .lead_views import NewPayment
from .utils import *

logger = logging.getLogger(__name__)

DEFAULT_PREFIX = 'TELVI'


class ProcessView(LoginView, BaseLandingView):
    prefix = DEFAULT_PREFIX

    def get_template(self):
        template_login = 'vn/subscribes/process.html'
        template_redeem = 'vn/subscribes/package.html'
        return template_login, template_redeem

    def after_login(self, request, template, context):
        context['prices'] = self.get_prices(request)
        context['email'] = request.POST.get('email')
        context['discount_code'] = 'SUBSCRIPT'
        context['lead_source'] = 'web-subscribes'
        context['web_tracking_lead_source'] = 'web-subscribes'
        print('after_login', context)
        return render(request, template, context)


def package(request):
    if request.method == 'POST':
        data = request.POST.dict()
        print(f"PackageView: {data}")
        # TODO: save to crm -> crm_id
        # TODO: save to subscription table (crm_id, is_subscription=True, user/password or session_token, time)

        return NewPayment().handle_registration_form(request)
