"""elsawebsite URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
	https://docs.djangoproject.com/en/1.9/topics/http/urls/
Examples:
Function views
	1. Add an import:  from my_app import views
	2. Add a URL to urlpatterns:  url(r'^$', views.home, name='home')
Class-based views
	1. Add an import:  from other_app.views import Home
	2. Add a URL to urlpatterns:  url(r'^$', Home.as_view(), name='home')
Including another URLconf
	1. Import the include() function: from django.conf.urls import url, include
	2. Add a URL to urlpatterns:  url(r'^blog/', include('blog.urls'))
"""
import logging

from django.conf.urls.i18n import i18n_patterns
from django.conf.urls import url, include
from django.urls import path
from django.contrib import admin
from django.http.response import HttpResponseRedirectBase, HttpResponseGone

from elsawebsite import views, utilities_views, landing_views_vn, landing_views_aff
from elsawebsite import landing_views
from elsawebsite import landing_views_promotion
from django.utils.translation import ugettext_lazy as _
from django.conf.urls.static import static
from django.conf import settings
from django.views.generic.base import RedirectView
from django.contrib.auth import views as auth_views

from elsawebsite.payment import vietnam_payment
from elsawebsite.urls_account import RedeemPromoCodeRedirectTo
from influencers import views as influencer_views

logger = logging.getLogger('django.request')

admin.site.site_header = 'Elsa Administrator'
urlpatterns = [
    url(r'^favicon.ico$', RedirectView.as_view(url='/assets/ico.ico/favicon.ico')),
    # url(r'^admin/', admin.site.urls),
    url(r'^i18n/', include('django.conf.urls.i18n')),
    # url(r"^dhl/", include('dhl.urls')),
    url(r"^discount/", include('discount.urls')),
    url(r"^api/", include('api.urls')),
    url(r'^inf/', include('influencers.urls')),
    url(r'^amb/', include('influencers.url_ambassadors')),
    url(r'^ema/', include('growth.urls')),
    url(r'^sa/', include('speech_analyzer.urls')),
    url(r'^combo/', include('combo.urls')),
    url(r'^config/', include('configuration.urls')),
    url(r'^zohoelsa/', include('zohoelsa.urls')),
    # url(r"^youglish$", views.Youglish.as_view(), name="youglish"),
    url(r'^promo/', include('elsawebsite.urls_promo')),
    url(r'^for-elsa-check-only/', include('elsawebsite.urls_promo_to_check')),
    url(r'^payment/', include('elsawebsite.urls_payment')),
    url(r'^internal/', include('elsawebsite.urls_utilities')),
    url(r'^app/', include('elsawebsite.urls_account')),
    url(r'^subscribes/', include('elsawebsite.urls_subscribes')),
    url(r'^covid19', include('elsawebsite.urls_covid19')),
    url(r'^auth/', include('social_django.urls', namespace='social')),
    url(r'^portal/', include('portal.urls')),

    url(r"^not-found", views.Page404View.as_view(), name="not-found"),
    url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),

    # url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),
    url(r"^notify_payoo$", vietnam_payment.PayooNotify.as_view(), name="notify_payoo_post"),
    url(r"^notify_momo$", vietnam_payment.MomoReturn.as_view(), name="notify_momo_post"),
    # url(r"^paypal1$", payment_views.PayPal.as_view(), name="paypal1"),

    # =============================
    url(r"^elsa-instant$", views.ElsaInstantView.as_view(), name="elsa-instant"),
    # url(r"^decemberevent2019", views.WordEventView.as_view(), name="word-event"),

    # ELSA WEBSITE PAGES -----------------------------------------------------------------------------------------------
    url(r"^contact-vn$", views.ContactVN.as_view(), name="contact-vn"),
    url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
    url(r"^privacy-vn$", views.PrivacyViView.as_view(), name="privacy"),
    url(r"^terms$", views.TermsView.as_view(), name="terms"),
    url(r"^terms-vn$", views.TermsViView.as_view(), name="terms"),
    # url(r"^test$", views.Test.as_view(), name="test"),
    url(r"^thankyou$", views.RegularPayment.as_view(), name="thankyou"),
    url(r"^unsubscribe$", views.unsubscribe, name="unsubscribe"),

    # LANDING PAGE --------------------------------------------------------------------------------------
    # url(r"^lp5-bame", landing_views_vn.FamilyPromotion.as_view(), name="lp5-bame"),
    # url(r"^hoctienganhvoiai$", landing_views_vn.LearnWithAI.as_view(), name="hoctienganhvoiai"),
    # url(r"^noitienganhvoiai$", landing_views_vn.SpeakWithAI.as_view(), name="noitienganhvoiai"),
    url(r"^vn$", landing_views_vn.ElsaVN.as_view(), name="vn"),
    # url(r"^vn-special$", landing_views_vn.ElsaVNSPECIAL.as_view(), name="vn-special"),
    url(r"^bd$", landing_views_vn.ElsaBDLandng.as_view(), name="bd"),
    # url(r"^vn-at$", landing_views_vn.ElsaVNAT.as_view(), name="vn-at"),
    url(r"^chuantienganh$", landing_views_vn.LearningEnglish.as_view(), name="chuantienganh"),
    # url(r"^nhatnghetinh$", landing_views_vn.NhatNgheTinh.as_view(), name="nhatnghetinh"),
    # -----
    # url(r"^op$", landing_views_vn.Adgo.as_view(), name="op"),
    # url(r"^op1$", landing_views_vn.OnlinePayment.as_view(), name="onlinepayment1"),
    # url(r"^vn-google$", landing_views_vn.ElsaVNSPECIALGOOGLE.as_view(), name="vn-google$"),
    # -------
    url(r"^student", landing_views_aff.LandingPageStudent.as_view(), name="student"),
    url(r"^shareasale", landing_views_aff.LandingPageShareASale.as_view(), name="shareasale"),

    # ---- redirect
    url(r"^redeem$", RedeemPromoCodeRedirectTo.as_view(), name="redeem"),
    url(r"^ja/$", influencer_views.JapanHomePageView.as_view(), name="home-ja"),
    url(r"^en/$", views.Home.as_view(), name="home-en"),
    url(r"^$", views.Home.as_view(), name="home"),
    url(r"^universal_signin_callback", views.UniversalSigninRedirectView.as_view(), name="universal_signin_callback")
]


class HttpResponseRedirect(HttpResponseRedirectBase):
    status_code = 307


class HttpResponsePermanentRedirect(HttpResponseRedirectBase):
    status_code = 307


class MyRedirectView(RedirectView):
    def post(self, request, *args, **kwargs):
        _url = self.get_redirect_url(*args, **kwargs)
        if url:
            if self.permanent:
                return HttpResponsePermanentRedirect(_url)
            else:
                return HttpResponseRedirect(_url)
        else:
            logger.warning(
                'Gone: %s', request.path,
                extra={'status_code': 410, 'request': request}
            )
            return HttpResponseGone()


class AdminLoginView(MyRedirectView):
    permanent = True

    def get_redirect_url(self, *args, **kwargs):
        return f'/internal/login?next={self.request.GET.get("next")}'


urlpatterns += i18n_patterns(
    url(r'^admin/login/?$', AdminLoginView.as_view(), name='admin-login'),
    url(r'^admin/dev-login/?$', admin.site.login, name='default-admin-login'),
    url(r'^admin/', admin.site.urls),
    # url(r"^$", views.Home.as_view(), name="home"),
    url(r"^home$", views.Home.as_view(), name="home2"),
    url(_(r"^career/"), views.Careersv2.as_view(), name="careers"),
    url(_(r"^faq/"), views.Faqs.as_view(), name="faqs"),
    url(_(r"^introduce/"), views.About.as_view(), name="introduce"),
    url(_(r"^contact"), views.Contact.as_view(), name="contact"),
    url(_(r"^contact/"), views.Contact.as_view(), name="contact"),
    url(r"^refund-guide", views.RefundGuide.as_view(), name="refund-guide"),
    url(r"^invite-friend$", views.InviteFriend.as_view(), name="invite-friend"),
    # url(r"^elsab2bsolution$", views.LandingPageB2BView.as_view(), name="elsab2bsolution"),
    # url(r"^b2bthankyou$", views.LPB2BThankYouView.as_view(), name="b2bthankyou"),
    # url(_(r"^product-b2b/"), views.LandingPageB2BView.as_view(), name="product-b2b"),
    url(_(r"^product-learn-english-elsa-speak/"), views.Products.as_view(), name="product"),
    url(_(r"^products/"), views.Products.as_view(), name="product"),
    # ----------------------------------------------------------------------------------------
    url("^promembership/",  RedirectView.as_view(pattern_name='product', permanent=True)),  # a link on home page
    url(r"^elsa-pro$",  RedirectView.as_view(pattern_name='product', permanent=True)),
    url(r"^product/?$", landing_views_promotion.MainPro.as_view(), name="product"),
    # url(r"^elsa-pro/(?P<referral_id>.*)/$", promotion_views.ElsaProView.as_view(), name="elsa-pro"),
    # url(r"^new-package$", landing_views_vn.ElsaVNSPECIALNEWPRICE.as_view(), name="vn-special-new"),
    # ----------------------------------------------------------------------------------------

    path("inf/", RedirectView.as_view(url="https://elsaspeak.com", permanent=False), name="inf_redirect"),
    url(r"^base/inf$", landing_views_aff.LandingPageBaseInf.as_view(), name="base_inf"),
    url(r'^promo/', include('elsawebsite.urls_promo')),
    url(r'^for-elsa-check-only/', include('elsawebsite.urls_promo_to_check')),
) + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# urlpatterns.append(url(r"^ja/$", influencer_views.JapanHomePageView.as_view(), name="home-ja"))
# admin reset password
# urlpatterns += [
#     url(r"^admin/password_reset/$", auth_views.PasswordResetView.as_view(), name="admin_password_reset"),
#     url(r"^admin/password_reset/done/$",
#         auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
#     url(r"^reset/<uidb64>/<token>/$", auth_views.PasswordResetConfirmView.as_view(),
#         name="password_reset_confirm"),
#     url(r"^reset/done/$", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
# ]


class InfluencerRedirectView(MyRedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/inf{self.request.get_full_path()}'


class PromoRedirectView(MyRedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/promo{self.request.get_full_path()}'


class PaymentRedirectView(MyRedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/payment{self.request.get_full_path()}'


class InternalRedirectView(MyRedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/internal{self.request.get_full_path()}'


class AccountRedirectView(MyRedirectView):
    def get_redirect_url(self, *args, **kwargs):
        return f'/app{self.request.get_full_path()}'


all_current_influencer = r"^aesla$|^maxip$|^cleversun$|^apc$|^asemlink$|^americanaccentcourse$|^ayni$|^bacduong$|^brazil$|^betteryou$|^chinguyen$|^choimirai$|^cindy$|^congbui$|^coquynh$|^dreamplex$|^ee$|^phil$|^eccyl$|^englishvlog$|^fptday$|^habac$|^haotruong$|^hienho$|^hoavan$|^hoctienganhnhanh$|^hoctienganhtrondoi$|^hotrovietluan$|^ieltsphucnguyen$|^idp$|^kennyn$|^khuyenhoc$|^kinyuunikki$|^kevinkien$|^lekhamart$|^learnwithtom$|^makeeasieryourlearning$|^mailam$|^mikaringojuice$|^moonesl$|^mynguyen$|^ngocbach$|^ngotongminhdat$|^nhitran$|^nikpeachey$|^openm$|^phatnguyen$|^santabanta$|^tienganhcothuy$|^techboxhindi$|^seanlaurence$|^sg$|^son$|^speakenglishfluently$|^talk2misslan$|^tienganhsieutoc$|^thaidinh$|^thanhlam$|^thaynamtienganh$|^tofluency$|^trangdang$|^trucquynh$|^triangleEnglish$|^tuhocIELTS9$|^clbsv$|^tu-hoc-noi-chuan-giong-my$|^tuvungcotloi$|^ucan$|^vacc2017$|^wao$|^welevn$|^willielts$|^hoclieumo$|^weblio$"
all_current_promo = r"^seac$|^yournextu$|^appspecialnpl$|^appspecialnph$|^testappspecial$|^xmasspecial$|^appspecial$|^appspecial-cd3$|^appspecial-cd4$|^ceospecial$|^day7special$|^emailspecial$|^erg$|^holidayspecial$|^fbspecial$|^press$|^welcomespecial$|^welcomespecial-en$|^fbinbox|^appspecial-vn$|^ceospecial-vn$|^day7special-vn$|^elsasupersale-vn$|^emailspecial-vn$|^fbspecial-vn$|^holidaySpecial-vn$|^vipdeal-vn$|^e-e-learning$|^appspecial-en$|^ceospecial-en$|^day7special-en$|^emailspecial-en$|^falldeal$|^fbspecial-en$|^holidaySpecial-en$|^vipdeal$|^specialdeal$"
all_current_payment = r"^momo-fix$|^payoo-fix$|^get-momo-url$|^get-payoo-form|^get-payoo-form-discount|^get-payoo-discount|^new-payment/thank-you/momo|^paypal1$|^new-payment/thank-you/paypal|^new-payment/thank-you/payoo|^quantity-payment|^payment$|^new-payment$|^new-payment-sendo$|^payment-noncod$|^payment-lead/(.*)$|^payment-deal/(.*)$|^ajax-payment|^ajax-global-lead|^ajax-check-lead|^check-payment|^validate-payment|^new-payment-discount$|^check-discount$|^check-discount-multi$|^check-discount-paypal$"
all_current_internal = r"^zoho$|^giaohang$|^statistics|^check-lead|^ajax-filters|^redirect-view|^logit|^googlec7e62fe3a5ce64c9.html$|^googlec54ae7914c848522$"
# all_app_related = r"^account$|^login$|^passwordReset$|^reset-password$|^redeem$|^kichhoat$|^signup$"
all_app_related = r"^account$|^login$|^passwordReset$|^reset-password$|^kichhoat$|^signup$"

urlpatterns += [
    # INFLUENCERS  -----------------------------------------------------------------------------------------------------
    url(all_current_influencer, InfluencerRedirectView.as_view()),
    # PROMOTIONS  ------------------------------------------------------------------------------------------------------
    url(all_current_promo, PromoRedirectView.as_view()),
    # PAYMENT  ---------------------------------------------------------------------------------------------------------
    url(all_current_payment, PaymentRedirectView.as_view()),
    # INTERNAL  --------------------------------------------------------------------------------------------------------
    url(all_current_internal, InternalRedirectView.as_view()),
    # ACCOUNT  ---------------------------------------------------------------------------------------------------------
    url(all_app_related, AccountRedirectView.as_view()),
]
