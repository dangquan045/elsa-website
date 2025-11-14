from django.conf.urls import url
from django.contrib.auth.decorators import login_required
from portal import views
from api import views_fundiin

urlpatterns = [
    url(r"^$", views.PaymentPortalView.as_view(), name="portal_home"),
    url(r"dashboard$", views.PaymentPortalView.as_view(), name="dashboard"),
    url(r"payment-fail-case$", login_required(views.VNPaymentFailCases.as_view()), name="payment_fail_cases"),
    url(r"botcake-momo$", login_required(views.RerunBotcakeMomo.as_view()), name="check_botcache_momo"),
    url(r"check-momo$", login_required(views.CheckMomo.as_view()), name="get_check_momo"),
    url(r"check-payoo$", login_required(views.CheckPayoo.as_view()), name="get_post_check_payoo"),
    url(r"^gsheet$", views.GsheetFailCases.as_view(), name="gsheet_report"),
    url(r"^fundiin-order$", login_required(views_fundiin.FundiinOrderView.as_view()), name="fundiin_view"),
    url(r"^rerun-paypal-local$", login_required(views.RerunPayPalLocal.as_view()), name="rerun_paypal"),
]
