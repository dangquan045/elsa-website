from django.http import HttpResponse
from django.shortcuts import (render, redirect)
from django.utils.translation import ugettext_lazy

from api.models import Subscription
from elsawebsite.utils.throttling import real_ip
from .account_views import LoginView, SignUp
from .landing_views import BaseLandingView
from .lead_views import NewPaymentSubscription
from .utils import *

logger = logging.getLogger(__name__)

DEFAULT_PREFIX = 'SUBSCRIPT'
sorry_message = ugettext_lazy('Service is not available! We are sorry for this inconvenient. Please try again later.')
not_found_message = ugettext_lazy('Sorry, we can not find your account, please try again later!')


class ProcessView(LoginView, BaseLandingView):
    prefix = DEFAULT_PREFIX

    def get_template(self):
        template_login = 'vn/subscribes/process.html'
        template_redeem = 'vn/subscribes/package.html'
        return template_login, template_redeem

    def after_login(self, request, template, context):
        context['prices'] = self.get_prices(request)
        context['email'] = request.POST.get('email')
        # context['phone'] = request.POST.get('phone')
        context['name'] = request.POST.get('name')
        context['discount_code'] = 'SUBSCRIPT'
        context['lead_source'] = 'web-subscribes'
        context['web_tracking_lead_source'] = 'web-subscribes'
        logger.info(f"Subscription Process: {context}")
        return render(request, template, context)


def package(request):
    if request.method == 'GET':
        return redirect('process')

    if request.method == 'POST':
        data = request.POST.dict()
        logger.info(f"Subscription Request: {data}")
        # TODO: save to crm -> crm_id (do on FE call /payment/ajax-payment)
        # TODO: save to subscription table
        Subscription.new(crm_id=data['record_id'],
                         email=data['email'],
                         membership=data['membership'],
                         name=data['name'],
                         phone=data['phone'],
                         session_token=data['session_token'],
                         user_ip=real_ip(request))

        return NewPaymentSubscription().handle_registration_form(request)


def signup(request):
    if request.method == 'GET':
        return redirect('process')

    if request.method == 'POST':
        data = SignUp().handle_signup(request)
        logger.info(f"Subscription Signup: {request.POST.dict()} {data}")
        response, headers, body = data['response'], data['headers'], data['body']
        context = {
            'status': 'error',
            'message': ''
        }
        if isinstance(response, str):
            context['message'] = response
        elif response.status_code == 201:
            context['status'] = 'success'
        elif response.status_code == 409:
            context['message'] = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập'
        elif 500 <= response.status_code < 600:  # 5xx
            context['message'] = sorry_message
        else:  # or response.status_code == 404
            context['message'] = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn'

        return HttpResponse(json.dumps(context), content_type='application/json')
