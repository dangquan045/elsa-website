from django.conf.urls import url
from django.contrib.auth.decorators import login_required
from portal import views
from api import views_fundiin

urlpatterns = [
    url("^$", views.PaymentPortalView.as_view(), name="portal_home"),
    url("dashboard/", views.PaymentPortalView.as_view(), name="dashboard"),
    url("payment-fail-case/", views.VNPaymentFailCases.as_view(), name="payment_fail_cases"),
    url("botcake-momo/", views.RerunBotcakeMomo.as_view(), name="check_botcache_momo"),
    url("check-momo/", views.CheckMomo.as_view(), name="get_check_momo"),
    url(r"^gsheet$", views.GsheetFailCases.as_view(), name="gsheet_report"),
    url(r"^fundiin-order", views_fundiin.FundiinOrderView.as_view(), name="fundiin-view"),
]
