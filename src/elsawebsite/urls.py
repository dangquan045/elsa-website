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
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls import url, include
from django.contrib import admin
from elsawebsite import views, free_campaign_views
from elsawebsite import payment_views
from elsawebsite import lead_views
from elsawebsite import utilities_views
from elsawebsite import landing_views
from elsawebsite import partner_views
from influencers import influencer_views
from elsawebsite import promotion_views
from elsawebsite import job_views
from elsawebsite import account_views
from django.utils.translation import ugettext_lazy as _
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.conf import settings
from django.views.generic.base import RedirectView
from django.contrib.auth import views as auth_views


urlpatterns = [
    url(r'^admin/', admin.site.urls),
    url(r'^i18n/', include('django.conf.urls.i18n')),
    url(r"^dhl/", include('dhl.urls')),
    # url(r"^discount/", include('discount.urls')),
    url(r"^api/", include('api.urls')),
    url(r'^inf/', include('influencers.urls')),
    url(r'^zohoelsa/', include('zohoelsa.urls')),
    url(r"^youglish$", views.Youglish.as_view(), name="youglish"),
    
    # PAYMENT PAGE  ----------------------------------------------------------------------------------------------------
    url(r"^momo-fix$", payment_views.MomoFix.as_view(), name="momo-fix"),
    url(r"^payoo-fix$", payment_views.PayooFix.as_view(), name="payoo-fix"),
    url(r"^get-momo-url$", lead_views.MomoUrl.as_view(), name="get-momo-url"),
    # url(r"^get-momo-url-custom-price$", lead_views.MomoUrlCustomPrice.as_view(), name="get-momo-url-custom-price"),
    url(r"^get-payoo-form", lead_views.PayooForm.as_view(), name="get-payoo-form"),
    # url(r"^get-momo-url-event$", lead_views.MomoUrlEvent.as_view(), name="get-momo-url-event"),
    url(r"^return_momo$", payment_views.MomoReturn.as_view(), name="return_momo"),
    url(r"^new-payment/thank-you/momo", payment_views.MomoReturn.as_view(), name="return_momo_get"),
    url(r"^notify_momo$", payment_views.MomoReturn.as_view(), name="notify_momo_post"),
    url(r"^paypal1$", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/paypal", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/payoo", payment_views.PayooNotify.as_view(), name="payoo_get"),
    url(r"^notify_payoo$", payment_views.PayooNotify.as_view(), name="notify_payoo_post"),
    
    # PROMOTION PAGE  --------------------------------------------------------------------------------------------------
    # Japan holiday promos
    url(r"^appspecialnpl$", promotion_views.AppSpecialnpl.as_view(), name="appspecialnpl"),
    url(r"^appspecialnph$", promotion_views.AppSpecialnph.as_view(), name="appspecialnph"),
    url(r"^testappspecial$", promotion_views.TestAppSpecial.as_view(), name="TestAppSpecial"),

    # English holiday promos
    url(r"^xmasspecial$", promotion_views.XmasSpecial.as_view(), name="appspecial-new"),
    url(r"^appspecial$", promotion_views.AppSpecialEN.as_view(), name="appspecial-en"),
    url(r"^appspecial-cd3$", promotion_views.AppSpecialCd3.as_view(), name="appspecial-cd3"),
    url(r"^appspecial-cd4$", promotion_views.AppSpecialCd4.as_view(), name="appspecial-cd4"),
    # url(r"^promembership", promotion_views.Promembership.as_view(), name="promembership"),  # go to i18n
    url(r"^ceospecial$", promotion_views.CEOSpecialEN.as_view(), name="ceospecial-en"),
    url(r"^day7special$", promotion_views.Day7SpecialEN.as_view(), name="day7special-en"),
    url(r"^emailspecial$", promotion_views.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^erg$", promotion_views.ERG.as_view(), name="erg"),
    url(r"^holidayspecial$", promotion_views.HolidaySpecial.as_view(), name="holidayspecial"),
    url(r"^fbspecial$", promotion_views.FacebookEN.as_view(), name="fbspecial-en"),
    url(r"^press$", promotion_views.PressVN.as_view(), name="press"),
    url(r"^welcomespecial$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    url(r"^welcomespecial-en$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),

    # VN holiday promos
    url(r"^fbinbox", promotion_views.FBInboxEN.as_view(), name="fbinbox"),
    url(r"^appspecial-vn$", promotion_views.AppSpecialVN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-vn$", promotion_views.CEOSpecialVN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-vn$", promotion_views.Day7SpecialVN.as_view(), name="day7special-vn"),
    url(r"^elsasupersale-vn$", promotion_views.SuperSaleVN.as_view(), name="elsasupersale-vn"),
    url(r"^emailspecial-vn$", promotion_views.EmailSpecialVN.as_view(), name="emailspecial-vn"),
    url(r"^fbspecial-vn$", promotion_views.FacebookVN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-vn$", promotion_views.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
    url(r"^vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
    url(r"^e-e-learning$", promotion_views.Mutsuo.as_view(), name="e-e-learning"),

    # Old links (redirected)
    url(r"^appspecial-en$", promotion_views.AppSpecialEN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-en$", promotion_views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-en$", promotion_views.Day7SpecialEN.as_view(), name="day7special-vn"),
    url(r"^emailspecial-en$", promotion_views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
    url(r"^falldeal$", RedirectView.as_view(pattern_name='emailspecial-en', permanent=True)),
    url(r"^fbspecial-en$", promotion_views.FacebookEN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-en$", promotion_views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
    url(r"^vipdeal$", RedirectView.as_view(pattern_name='ceospecial-en', permanent=True)),
    url(r"^specialdeal$", RedirectView.as_view(pattern_name='appspecial-en', permanent=True)),


    # LANDING PAGE AND LEAD VIEWS --------------------------------------------------------------------------------------
    url(r"^lp5-bame", landing_views.FamilyPromotion.as_view(), name="lp5-bame"),
    url(r"^hoctienganhvoiai$", landing_views.LearnWithAI.as_view(), name="hoctienganhvoiai"),
    url(r"^noitienganhvoiai$", landing_views.SpeakWithAI.as_view(), name="noitienganhvoiai"),
    url(r"^vn$", landing_views.ElsaVN.as_view(), name="vn"),
    url(r"^vn-special$", landing_views.ElsaVNSPECIAL.as_view(), name = "vn-special"),
    url(r"^bd$", landing_views.ElsaBDLandng.as_view(), name="bd"),
    url(r"^vn-at$", landing_views.ElsaVNAT.as_view(), name="vn-at"),
    url(r"^chuantienganh$", landing_views.LearningEnglish.as_view(), name="chuantienganh"),
    url(r"^nhatnghetinh$", landing_views.NhatNgheTinh.as_view(), name="nhatnghetinh"),
    # -----
    url(r"^op$", landing_views.Adgo.as_view(), name="op"),
    url(r"^op1$", landing_views.OnlinePayment.as_view(), name="onlinepayment1"),

    # ----- quantity options
    url(r"^quantity-payment", landing_views.QuantityPayment.as_view(), name="quantity-payment"),

    # -----
    # url(r"^vn-blackfriday$", views.ElsaVNCOD.as_view(), name="vn-cod"),
    # url(r"^vn-newyeareve$", views.ElsaVNNewYear.as_view(), name="vn-newyeareve$"),
    url(r"^vn-google$", landing_views.ElsaVNSPECIALGOOGLE.as_view(), name="vn-google$"),

    url(r"^student", landing_views.LandingPageStudent.as_view(), name="student"),
    # -----
    # Influencers/partner
    url(r"^seac$", partner_views.SeacTH.as_view(), name="seacthailand-en"),
    url(r"^yournextu$", partner_views.SeacYournextu.as_view(), name="yournextu-en"),

    # -----
    # lead views
    url(r"^payment$", lead_views.PaymentCOD.as_view(), name="payment"),  # (only) api (GET) save COD info (leadsForm)

    url(r"^new-payment$", lead_views.NewPayment.as_view(), name="new-payment"),
    url(r"^new-payment-sendo$", lead_views.NewPaymentSendo.as_view(), name="new-payment-sendo"),  # just no paypal and cod
    url(r"^payment-noncod$", lead_views.PaymentNonCOD.as_view(), name="new-payment-noncod"),

    url(r"^payment-lead/(.*)$", lead_views.PaymentLead.as_view(), name="payment-lead"),
    url(r"^payment-deal/(.*)$", lead_views.PaymentDeal.as_view(), name="payment-deal"),

    url(r"^ajax-payment", lead_views.AjaxPayment.as_view(), name="ajax-payment"),
    url(r"^ajax-check-lead", lead_views.AjaxCheckLead.as_view(), name="ajax-check-lead"),
    url(r"^check-payment", lead_views.CheckPayment.as_view(), name="check-payment"),
    url(r"^validate-payment", lead_views.ValidatePayment.as_view(), name="validate-payment"),

    # -----
    url(r"^new-payment-discount$", lead_views.NewPaymentDiscount.as_view(), name="new-payment-discount$"),
    url(r"^check-discount$", lead_views.DiscountAPI.as_view(), name="check-discount$"),
    url(r"^check-discount-multi$", lead_views.DiscountMultiAPI.as_view(), name="check-discount-multi$"),
    url(r"^check-discount-paypal$", lead_views.DiscountAPIPaypal.as_view(), name="check-discount-paypal$"),
    # UTILITIES  -------------------------------------------------------------------------------------------------------
    url(r"^zoho$", utilities_views.Zoho.as_view(), name="zoho"),
    url(r"^giaohang$", utilities_views.GiaoHang.as_view(), name="giaohang"),
    url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),
    url(r"^statistics", utilities_views.Statistics.as_view(), name="statistics"),
    url(r"^check-lead", utilities_views.ChechLead.as_view(), name="check-lead"),
    url(r"^ajax-filters", utilities_views.AjaxFilters.as_view(), name="statistics"),
    url(r"^redirect-view", utilities_views.RedirectWebView.as_view(), name="redirect-view"),
    url(r"^testzoho", utilities_views.TestZoho.as_view(), name="testzoho"),
    url(r"^logit", utilities_views.Logit.as_view(), name="logit"),

    # JOB LISTINGS  ----------------------------------------------------------------------------------------------------
    # TODO: remove these link
    url(r"^backend$", job_views.Backend.as_view(), name="backend"),
    url(r"^devops$", job_views.DevOps.as_view(), name="devops"),
    url(r"^qa-engineer$", job_views.QAEngineer.as_view(), name="qa-engineer"),
    url(r"^seniorios$", job_views.SeniorIOS.as_view(), name="seniorios"),
    url(r"^ios$", job_views.IOS.as_view(), name="ios"),
    url(r"^vp$", job_views.VP.as_view(), name="vp"),
    url(r"^ssp$", job_views.SSP.as_view(), name="ssp"),
    url(r"^sp$", job_views.SP.as_view(), name="sp"),
    url(r"^jp-country-manager$", job_views.JPCountryManager.as_view(), name="jp-country-manager"),
    url(r"^juniorbackend$", job_views.JuniorBackend.as_view(), name="juniorbackend"),
    url(r"^juniorfrontend$", job_views.JuniorFrontend.as_view(), name="juniorfrontend"),
    url(r"^seniordesigner$", job_views.SeniorDesigner.as_view(), name="seniordesigner"),
    url(r"^integrationandroid$", job_views.IntegrationAndroid.as_view(), name="integrationandroid"),
    url(r"^integrationbackend$", job_views.IntegrationBackend.as_view(), name="integrationbackend"),
    url(r"^fullstack$", job_views.FullStack.as_view(), name="fullstack"),
    url(r"^performance-marketing$", job_views.PerformanceMarketing.as_view(), name="performance-marketing"),
    url(r"^brand-communication$", job_views.BrandCommunication.as_view(), name="brand-communication"),
    url(r"^telesales-executive$", job_views.TelesalesExec.as_view(), name="telesales-executive"),

    # google verification
    url(r"^googlec7e62fe3a5ce64c9.html$", views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
    url(r"^googlec54ae7914c848522$", views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),


    # =============================
    url(r"^elsa-instant$", views.ElsaInstantView.as_view(), name="elsa-instant"),
    url(r"^decemberevent2019", views.WordEventView.as_view(), name="word-event"),

    # ELSA WEBSITE PAGES -----------------------------------------------------------------------------------------------
    # url(r"^$", views.Home.as_view(), name="home"),
    # url(r"^products", views.Products.as_view(), name="v2-product"),
    # url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
    # url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
    url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
    # url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
    # url(r"^about$", views.About.as_view(), name="about"),
    # url(r"^contact$", views.Contact.as_view(), name="contact"),


    url(r"^contact-vn$", views.ContactVN.as_view(), name="contact-vn"),
    url(r"^account$", account_views.Dashboard.as_view(), name="dashboard"),
    url(r"^login$", account_views.LoginView.as_view(), name="login"),
    url(r"^passwordReset$", account_views.resetPassword, name="passwordReset"),
    url(r"^reset-password$", account_views.ResetPassView.as_view(), name="reset-password"),
    url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
    url(r"^privacy-vn$", views.PrivacyViView.as_view(), name="privacy"),
    url(r"^redeem$", account_views.RedeemVoucherView.as_view(), name="redeem"),
    url(r"^kichhoat$", account_views.RedeemVoucherView.as_view(), name="redeem-vn"),
    url(r"^signup$", account_views.SignUp.as_view(), name="signUp"),
    url(r"^terms$", views.TermsView.as_view(), name="terms"),
    url(r"^terms-vn$", views.TermsViView.as_view(), name="terms"),
    url(r"^test$", views.Test.as_view(), name="test"),
    url(r"^thankyou$", views.RegularPayment.as_view(), name="thankyou"),
    url(r"^unsubscribe$", views.unsubscribe, name="unsubscribe"),


    url(r"^covid19-vnforall$", free_campaign_views.LandingCovid19AllView.as_view(), name="covid19-vn"),
    url(r"^covid19-edu2$", free_campaign_views.LandingCovid19PartnerEDU2View.as_view(), name="covid19-edu2"),
    # covid19-edu2
    url(r"^covid19-vn$", free_campaign_views.LandingCovid19View.as_view(), name="landing-covid19"),
    url(r"^covid19$", free_campaign_views.LandingCovid19GlobalView.as_view(), name="covid19-global"),
    url(r"^covid19-id$", free_campaign_views.LandingCovid19IndoView.as_view(), name="covid19-id"),
    url(r"^covid19-th$", free_campaign_views.LandingCovid19ThaiView.as_view(), name="covid19-th"),
    url(r"^covid19-ja$", free_campaign_views.LandingCovid19JapanView.as_view(), name="covid19-ja"),


    # url(r"^v2/home", views.Homev2.as_view(), name="v2-home"),

    url(r"^not-found", views.Page404View.as_view(), name="not-found"),
]


urlpatterns += i18n_patterns(
    # url(r"^$", lambda _: redirect("/home")),
    url(r"^$", views.Home.as_view(), name="home"),
    # url(r"^products", views.Products.as_view(), name="v2-product"),
    # url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
    # url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
    # url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
    url(_(r"^career/"), views.Careersv2.as_view(), name="careers"),
    # url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
    url(_(r"^faq/"), views.Faqs.as_view(), name="faqs"),
    # url(r"^about$", views.About.as_view(), name="about"),
    url(_(r"^introduce/"), views.About.as_view(), name="introduce"),
    # url(_(r"^about-us/"), views.AboutUs.as_view(), name="about-us"),
    url(_(r"^contact"), views.Contact.as_view(), name="contact"),
    url(_(r"^contact/"), views.Contact.as_view(), name="contact"),
    url(r"^refund-guide", views.RefundGuide.as_view(), name="refund-guide"),
    url(r"^invite-friend$", views.InviteFriend.as_view(), name="invite-friend"),
    url(r"^elsab2bsolution$", views.LandingPageB2BView.as_view(), name="elsab2bsolution"),
    url(_(r"^product-b2b/"), views.LandingPageB2BView.as_view(), name="product-b2b"),
    # url(_(r"^success-stories/"), views.SuccessStories.as_view(), name="success-stories"),
    url(_(r"^product-learn-english-elsa-speak/"), views.Products.as_view(), name="product"),
    # ----------------------------------------------------------------------------------------
    url(_(r"^promembership/"), promotion_views.Promembership.as_view(), name="promembership"), # a link on home page
    # ----------------------------------------------------------------------------------------
    url(r"^appspecial$", promotion_views.AppSpecialEN.as_view(), name="appspecial-en"),  # just translate
    url(r"^testappspecial$", promotion_views.TestAppSpecial.as_view(), name="TestAppSpecial"),
    url(r"^emailspecial$", promotion_views.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^holidaySpecial$", promotion_views.HolidaySpecial.as_view(), name="holidaySpecial"),
    url(r"^day7special$", promotion_views.Day7SpecialEN.as_view(), name="day7special-en"),
    url(r"^welcomespecial$", promotion_views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    url(r"^inf$", landing_views.LandingPageDiscount.as_view(), name="inf"),
    url(r"^aff$", landing_views.LandingPageAffiliate.as_view(), name="aff"),
) + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# admin reset password
urlpatterns += [
    url(r"^admin/password_reset/$", auth_views.PasswordResetView.as_view(), name="admin_password_reset"),
    url(r"^admin/password_reset/done/$",
        auth_views.PasswordResetDoneView.as_view(), name="password_reset_done"),
    url(r"^reset/<uidb64>/<token>/$", auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm"),
    url(r"^reset/done/$", auth_views.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
]


class InfluencerRedirectView(RedirectView):
    def get_redirect_url(self, *args, **kwargs):
        # TODO: add / when merging to general view
        return f'inf{self.request.get_full_path()}'


all_current_influencer = r"^aesla$|^maxip$|^cleversun$|^apc$|^asemlink$|^americanaccentcourse$|^ayni$|^bacduong$|^brazil$|^betteryou$|^chinguyen$|^choimirai$|^cindy$|^congbui$|^coquynh$|^dreamplex$|^ee$|^phil$|^eccyl$|^englishvlog$|^fptday$|^habac$|^haotruong$|^hienho$|^hoavan$|^hoctienganhnhanh$|^hoctienganhtrondoi$|^hotrovietluan$|^ieltsphucnguyen$|^idp$|^kennyn$|^khuyenhoc$|^kinyuunikki$|^kevinkien$|^lekhamart$|^learnwithtom$|^makeeasieryourlearning$|^mailam$|^mikaringojuice$|^moonesl$|^mynguyen$|^ngocbach$|^ngotongminhdat$|^nhitran$|^nikpeachey$|^openm$|^phatnguyen$|^santabanta$|^tienganhcothuy$|^techboxhindi$|^seanlaurence$|^sg$|^son$|^speakenglishfluently$|^talk2misslan$|^tienganhsieutoc$|^thaidinh$|^thanhlam$|^thaynamtienganh$|^tofluency$|^trangdang$|^trucquynh$|^triangleEnglish$|^tuhocIELTS9$|^clbsv$|^tu-hoc-noi-chuan-giong-my$|^tuvungcotloi$|^ucan$|^vacc2017$|^wao$|^welevn$|^willielts$|^hoclieumo$|^weblio$"
urlpatterns += [
    # INFLUENCERS  -----------------------------------------------------------------------------------------------------
    url(all_current_influencer, InfluencerRedirectView.as_view()),  # redirect all the rest to inf/... (not ending with /)

    # url(r"^aesla$", influencer_views.Aesla.as_view(), name="aesla"),
    # url(r"^maxip$", influencer_views.MaxIP.as_view(), name="maxip"),
    # url(r"^cleversun$", influencer_views.CleverSun.as_view(), name="cleversun"),
    # url(r"^apc$", influencer_views.APC.as_view(), name="apc"),
    # url(r"^asemlink$", influencer_views.ASEM.as_view(), name="asemlink"),
    # url(r"^americanaccentcourse$", influencer_views.AmericanAccentCourse.as_view(), name="AmericanAccentCourse"),
    # url(r"^ayni$", influencer_views.Ayni.as_view(), name="ayni"),
    # url(r"^bacduong$", influencer_views.BacDuong.as_view(), name="bacduong"),
    # url(r"^brazil$", influencer_views.Brazil.as_view(), name="brazil"),
    # url(r"^betteryou$", influencer_views.BetterYou.as_view(), name="betteryou"),
    # url(r"^chinguyen$", influencer_views.ChiNguyen.as_view(), name="chinguyen"),
    # url(r"^choimirai$", influencer_views.Choimirai.as_view(), name="choimirai"),
    # url(r"^cindy$", influencer_views.Cindy.as_view(), name="cindy"),
    # url(r"^congbui$", influencer_views.CongBui.as_view(), name="congbui"),
    # url(r"^coquynh$", influencer_views.CoQuynh.as_view(), name="coQuynh"),
    # url(r"^dreamplex$", influencer_views.DreamPlex.as_view(), name="dreamplex"),
    # url(r"^ee$", influencer_views.Phil.as_view(), name="ee"),
    # url(r"^phil$", influencer_views.Phil.as_view(), name="phil"),
    # url(r"^eccyl$", influencer_views.ECCYL.as_view(), name="eccyl"),
    # url(r"^englishvlog$", influencer_views.EnglishVlog.as_view(), name="englishvlog"),
    # url(r"^fptday$", influencer_views.FptDay.as_view(), name="fptday"),
    # url(r"^habac$", influencer_views.HaBac.as_view(), name="habac"),
    # url(r"^haotruong$", influencer_views.HaoTruong.as_view(), name="haotruong"),
    # url(r"^hienho$", influencer_views.HienHo.as_view(), name="hienho"),
    # url(r"^hoavan$", influencer_views.HoaVan.as_view(), name="hoavan"),
    # url(r"^hoctienganhnhanh$", influencer_views.HocTiengAnhNhanh.as_view(), name="hoctienganhnhanh"),
    # url(r"^hoctienganhtrondoi$", influencer_views.HocTiengAnhTronDoi.as_view(), name="hoctienganhtrondoi"),
    # url(r"^hotrovietluan$", influencer_views.VietLuan.as_view(), name="hotrovietluan"),
    # url(r"^ieltsphucnguyen$", influencer_views.PhucNguyen.as_view(), name="ieltsphucnguyen"),
    # url(r"^idp$", influencer_views.IDP.as_view(), name="idp"),
    # url(r"^kennyn$", influencer_views.KennyN.as_view(), name="KennyN"),
    # url(r"^khuyenhoc$", influencer_views.KhuyenHoc.as_view(), name="KhuyenHoc"),
    # url(r"^kinyuunikki$", influencer_views.Kinyuunikki.as_view(), name="kinyuunikki"),
    # url(r"^kevinkien$", influencer_views.KevinKien.as_view(), name="kevinkien"),
    # url(r"^lekhamart$", influencer_views.LeKha.as_view(), name="lekhamart"),
    # url(r"^learnwithtom$", influencer_views.LearnWithTom.as_view(), name="learnwithtom"),
    # url(r"^makeeasieryourlearning$", influencer_views.MakeEasierYourLearning.as_view(), name="makeeasieryourlearning"),
    # url(r"^mailam$", influencer_views.MaiLam.as_view(), name="mailam"),
    # url(r"^mikaringojuice$", influencer_views.MikaringoJuice.as_view(), name="mikaringojuice"),
    # url(r"^moonesl$", influencer_views.MoonESL.as_view(), name="moonesl"),
    # url(r"^mynguyen$", influencer_views.MyNguyen.as_view(), name="mynguyen"),
    # url(r"^ngocbach$", influencer_views.NgocBach.as_view(), name="ngocbach"),
    # url(r"^ngotongminhdat$", influencer_views.NgoDat.as_view(), name="ngotongminhdat"),
    # url(r"^nhitran$", influencer_views.NhiTran.as_view(), name="nhitran"),
    # url(r"^nikpeachey$", influencer_views.NikPeachey.as_view(), name="NikPeachey"),
    # url(r"^openm$", influencer_views.OpenM.as_view(), name="openm"),
    # url(r"^phatnguyen$", influencer_views.PhatNguyen.as_view(), name="phatnguyen"),
    # url(r"^santabanta$", influencer_views.SantaBanta.as_view(), name="santabanta"),
    # url(r"^tienganhcothuy$", influencer_views.TiengAnhCoThuy.as_view(), name="tienganhcothuy"),
    # url(r"^techboxhindi$", influencer_views.TechboxHindi.as_view(), name="TechboxHindi"),
    # url(r"^seanlaurence$", influencer_views.SeanLaurence.as_view(), name="seanlaurence"),
    # url(r"^sg$", influencer_views.Singapore.as_view(), name="singapore"),
    # url(r"^son$", influencer_views.Son.as_view(), name="son"),
    # url(r"^speakenglishfluently$", influencer_views.EnglishFluently.as_view(), name="SpeakEnglishFluently"),
    # url(r"^talk2misslan$", influencer_views.MissLan.as_view(), name="talk2misslan"),
    # url(r"^tienganhsieutoc$", influencer_views.SieuToc.as_view(), name="tiengAnhSieuToc"),
    # url(r"^thaidinh$", influencer_views.ThaiDinh.as_view(), name="thaidinh"),
    # url(r"^thanhlam$", influencer_views.ThanhLam.as_view(), name="thanhlam"),
    # url(r"^thaynamtienganh$", influencer_views.ThayNam.as_view(), name="thaynamtienganh"),
    # url(r"^tofluency$", influencer_views.ToFluency.as_view(), name="tofluency"),
    # url(r"^trangdang$", influencer_views.TrangDang.as_view(), name="trangdang"),
    # url(r"^trucquynh$", influencer_views.TrucQuynh.as_view(), name="trucquynh"),
    # url(r"^triangleEnglish$", influencer_views.TriangleEnglish.as_view(), name="triangleEnglish"),
    # url(r"^tuhocIELTS9$", influencer_views.IELTS.as_view(), name="tuhocIELTS9"),
    # url(r"^clbsv$", influencer_views.Clbsv.as_view(), name="clbsv"),
    # url(r"^tu-hoc-noi-chuan-giong-my$", influencer_views.NoiChuan.as_view(), name="tu-hoc-noi-chuan-giong-my"),
    # url(r"^tuvungcotloi$", influencer_views.TuVung.as_view(), name="tuvungcotloi"),
    # url(r"^ucan$", influencer_views.UCAN.as_view(), name="ucan"),
    # url(r"^vacc2017$", influencer_views.Vacc.as_view(), name="vacc2017"),
    # url(r"^wao$", influencer_views.Wao.as_view(), name="wao"),
    # url(r"^welevn$", influencer_views.WeleVN.as_view(), name="welevn"),
    # url(r"^willielts$", influencer_views.Willielts.as_view(), name="willielts"),
    # url(r"^hoclieumo$", influencer_views.QuynhAnh.as_view(), name="quynhanhvu"),
]
