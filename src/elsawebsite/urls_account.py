from django.conf.urls import url
from django.shortcuts import redirect
from django.views import View

from elsawebsite import account_views


class RedeemPromoCodeRedirectTo(View):
    def get(self, request):
        return redirect('/en/redeem-promo-code/')

class AccountPageRedirect(View):
    def get(self, request):
        return redirect('/en/profile/account/')


urlpatterns = [
    url(r"^account$", AccountPageRedirect.as_view(), name="dashboard"),
    url(r"^login$", account_views.LoginView.as_view(), name="login"),
    url(r"^passwordReset$", account_views.resetPassword, name="passwordReset"),
    url(r"^reset-password$", account_views.ResetPassView.as_view(), name="reset-password"),
    url(r"^redeem$", RedeemPromoCodeRedirectTo.as_view(), name="redeem"),
    url(r"^activate-voucher-code$", account_views.RedeemVoucherView.as_view(), name="activate-voucher-code"),
    url(r"^kichhoat$", account_views.RedeemVoucherView.as_view(), name="redeem-vn"),
    url(r"^signup$", account_views.LoginView.as_view(), name="signUp"),
]
