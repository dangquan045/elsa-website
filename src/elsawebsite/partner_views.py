# from django.conf import settings
# from django.shortcuts import render
#
# from elsawebsite.discount_plan import ORDER_DESCRIPTION
# from .utils import *
# from .landing_views import BaseLandingView
#
# logger = logging.getLogger(__name__)
#
#
# class SeacTH(BaseLandingView):
#     page_template = 'promo_campaigns/seac_new_template.html'
#     paypal_code = "AW8HVUM8ZBRHG"
#     title = 'สุดยอด Application ฝึกพูดและสื่อสารภาษาอังกฤษ'
#     logo_name = 'assets/third-party/logo/seac.png'
#     prefix = 'BDSEACTH'
#
#     def get(self, request):
#         country = get_ip(request)
#         device = "!iPhone"
#         try:
#             user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
#             if "iphone" in user_agent.lower():
#                 device = "iPhone"
#         except:
#             logger.error('Failed to get user agent')
#
#         return render(request, self.page_template, {
#             'environ': settings.ENVIRON,
#             'title': self.title,
#             'discount_code': self.prefix,
#             'paypal_code': self.paypal_code,
#             'special_bogo_display': 'none !important;',
#             'facebook_ids': facebook_ids(),
#             'country': country,
#             'device': device,
#             'elsa_info': ELSA_INFO,
#             'prices': self.get_prices(request),
#             'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
#             'logo_name': self.logo_name,
#         })
#
#
# class SeacYournextu(SeacTH):
#     # page_template = 'promo_campaigns/seac_yournextu_new_template.html'
#     paypal_code = 'SC7NU47SY597E'
#     prefix = 'BDUNYTH'
#     logo_name = 'assets/third-party/logo/yournextu.png'
