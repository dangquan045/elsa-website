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
from elsawebsite import views
from elsawebsite import payment_views
from elsawebsite import lead_views
from elsawebsite import utilities_views
from elsawebsite import landing_views
from elsawebsite import partner_views
from django.utils.translation import ugettext_lazy as _
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.conf import settings
from django.views.generic.base import RedirectView
from django.contrib.auth import views as auth_views

urlpatterns = [
    url(r'^admin/', admin.site.urls),
    # elsa website pages
    url(r"^$", views.Homev2.as_view(), name="home"),
    # url(r"^$", lambda _: redirect("/home")),
    url(r"^about$", views.About.as_view(), name="about"),
    url(r"^contact$", views.Contact.as_view(), name="contact"),
    url(r"^contact-vn$", views.ContactVN.as_view(), name="contact-vn"),
    url(r"^dashboard$", views.Dashboard.as_view(), name="dashboard"),
    url(r"^login$", views.LoginView.as_view(), name="login"),
    url(r"^passwordReset$", views.resetPassword, name="passwordReset"),
    url(r"^reset-password$", views.ResetPassView.as_view(), name="reset-password"),
    url(r'^inf/', include('influencers.urls')),
    url(r"^momo-fix$", payment_views.MomoFix.as_view(), name="momo-fix"),
    url(r"^payoo-fix$", payment_views.PayooFix.as_view(), name="payoo-fix"),
    url(r"^get-momo-url$", lead_views.MomoUrl.as_view(), name="get-momo-url"),
    url(r"^get-momo-url-custom-price$", lead_views.MomoUrlCustomPrice.as_view(), name="get-momo-url-custom-price"),
    url(r"^get-payoo-form", lead_views.PayooForm.as_view(), name="get-payoo-form"),
    url(r"^get-momo-url-event$", lead_views.MomoUrlEvent.as_view(), name="get-momo-url-event"),
    url(r"^return_momo$", payment_views.MomoReturn.as_view(), name="return_momo"),
    url(r"^new-payment/thank-you/momo", payment_views.MomoReturn.as_view(), name="return_momo_get"),
    url(r"^notify_momo$", payment_views.MomoReturn.as_view(), name="notify_momo_post"),
    url(r"^paypal1$", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/paypal", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/payoo", payment_views.PayooNotify.as_view(), name="payoo_get"),
    # url(r"^payoo$", payment_views.Payoo.as_view(), name="payoo"),
    url(r"^notify_payoo$", payment_views.PayooNotify.as_view(), name="notify_payoo_post"),
    url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
    url(r"^privacy-vn$", views.PrivacyViView.as_view(), name="privacy"),
    url(r"^redeem$", views.RedeemVoucherView.as_view(), name="redeem"),
    url(r"^kichhoat$", views.RedeemVoucherView.as_view(), name="redeem-vn"),
    url(r"^signup$", views.SignUp.as_view(), name="signUp"),
    url(r"^terms$", views.TermsView.as_view(), name="terms"),
    url(r"^terms-vn$", views.TermsViView.as_view(), name="terms"),
    url(r"^test$", views.Test.as_view(), name="test"),
    url(r"^thankyou$", views.RegularPayment.as_view(), name="thankyou"),
    url(r"^unsubscribe$", views.unsubscribe, name="unsubscribe"),


    # Pair campaign - payment custom price
    # ---------------------
    # url(r"^vn-blackfriday$", views.ElsaVNCOD.as_view(), name="vn-cod"),
    # url(r"^new-payment-no-online$", lead_views.NewPaymentCODBlackFriday.as_view(), name="new-payment-no-online"),
    url(r"^vn-newyeareve$", views.ElsaVNNewYear.as_view(), name="vn-newyeareve$"),
    url(r"^new-payment-newyeareve$$", lead_views.NewPaymentNEWYEAREVE.as_view(), name="new-payment-newyeareve$"),
    # ---------------------
    url(r"^vn-google$", views.ElsaVNSPECIALGOOGLE.as_view(), name="vn-google$"),
    url(r"^new-payment-google$", lead_views.NewPaymentGoogle.as_view(), name="new-payment-google"),
    # ---------------------
    url(r"^vn-test$", views.ElsaVNTest.as_view(), name="vn"),  # to be removed?
    url(r"^payment-test$", lead_views.NewPayment.as_view(), name="payment-test"),
    # ---------------------
    url(r"^inf$", landing_views.LandingPageDiscount.as_view(), name="inf"),
    url(r"^new-payment-discount$", lead_views.NewPaymentDiscount.as_view(), name="new-payment-discount$"),
    url(r"^check-discount$", lead_views.DiscountAPI.as_view(), name="check-discount$"),
    # ---------------------
    # Influencers/partner
    # url(r"^testseac$", partner_views.SeacTH.as_view(), name="testseac"),
    url(r"^seac$", partner_views.SeacTH.as_view(), name="seacthailand-en"),
    url(r"^yournextu$", partner_views.SeacYournextu.as_view(), name="yournextu-en"),
    # UTILITIES
    url(r"^zoho$", utilities_views.Zoho.as_view(), name="zoho"),
    url(r"^giaohang$", utilities_views.GiaoHang.as_view(), name="giaohang"),
    url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),

    # LEAD VIEWS
    url(r"^payment$", lead_views.PaymentCOD.as_view(), name="payment"),  # (only) api (GET) save COD info (leadsForm)


    url(r"^payment_pmax$", lead_views.Payment.as_view(), name="payment_pmax"),  # (only) api (POST) (payment-form)
    url(r"^vn-special-payment-pmax$", lead_views.Payment.as_view(), name="vn-special-payment-pmax"),
    url(r"^payment_chin$", lead_views.Payment.as_view(), name="payment_chin"),
    url(r"^vn-special-payment-chin$", lead_views.Payment.as_view(), name="vn-special-payment-chin"),
    # url(r"^payment1$", lead_views.Payment.as_view(), name="payment1"),
    # url(r"^payment-vn-1-year$", lead_views.Payment.as_view(), name="payment-one-year"),
    # url(r"^payment-vn-lifetime$", lead_views.Payment.as_view(), name="payment-lifetime"),
    # url(r"^payment_at$", lead_views.Payment.as_view(), name="payment_at"),

    url(r"^new-payment$", lead_views.NewPayment.as_view(), name="new-payment"),
    url(r"^payment-noncod$", lead_views.PaymentNonCOD.as_view(), name="new-payment-noncod"),
    url(r"^new-payment-event$", lead_views.NewPaymentEvent.as_view(), name="new-payment-event"),
    url(r"^new-payment-sendo$", lead_views.NewPaymentSendo.as_view(), name="new-payment-sendo"),
    # url(r"^payment2$", lead_views.Payment.as_view(), name="payment2"),
    # url(r"^payment5$", lead_views.Payment.as_view(), name="payment5"),
    # url(r"^payment-a", lead_views.PaymentNew.as_view(), name="payment-a"),
    # url(r"^payment-b", lead_views.PaymentNew.as_view(), name="payment-b"),
    # url(r"^payment-c", lead_views.PaymentNew.as_view(), name="payment-c"),
    url(r"^payment-instapage", lead_views.PaymentInstapage.as_view(), name="payment-instapage"),
    url(r"^payment-lead/(.*)$", lead_views.PaymentLead.as_view(), name="payment-lead"),
    url(r"^payment-deal/(.*)$", lead_views.PaymentDeal.as_view(), name="payment-deal"),

    url(r"^ajax-payment", lead_views.AjaxPayment.as_view(), name="ajax-payment"),
    url(r"^ajax-check-lead", lead_views.AjaxCheckLead.as_view(), name="ajax-check-lead"),
    url(r"^check-payment", lead_views.CheckPayment.as_view(), name="check-payment"),

    # JOB LISTINGS
    url(r"^backend$", views.Backend.as_view(), name="backend"),
    url(r"^devops$", views.DevOps.as_view(), name="devops"),
    url(r"^qa-engineer$", views.QAEngineer.as_view(), name="qa-engineer"),
    url(r"^seniorios$", views.SeniorIOS.as_view(), name="seniorios"),
    url(r"^ios$", views.IOS.as_view(), name="ios"),
    url(r"^vp$", views.VP.as_view(), name="vp"),
    url(r"^ssp$", views.SSP.as_view(), name="ssp"),
    url(r"^sp$", views.SP.as_view(), name="sp"),
    url(r"^jp-country-manager$", views.JPCountryManager.as_view(), name="jp-country-manager"),
    url(r"^juniorbackend$", views.JuniorBackend.as_view(), name="juniorbackend"),
    url(r"^juniorfrontend$", views.JuniorFrontend.as_view(), name="juniorfrontend"),
    url(r"^seniordesigner$", views.SeniorDesigner.as_view(), name="seniordesigner"),
    url(r"^integrationandroid$", views.IntegrationAndroid.as_view(), name="integrationandroid"),
    url(r"^integrationbackend$", views.IntegrationBackend.as_view(), name="integrationbackend"),
    url(r"^fullstack$", views.FullStack.as_view(), name="fullstack"),
    url(r"^performance-marketing$", views.PerformanceMarketing.as_view(), name="performance-marketing"),
    url(r"^brand-communication$", views.BrandCommunication.as_view(), name="brand-communication"),
    url(r"^telesales-executive$", views.TelesalesExec.as_view(), name="telesales-executive"),

    # Influencers
    url(r"^aesla$", views.Aesla.as_view(), name="aesla"),
    url(r"^maxip$", views.MaxIP.as_view(), name="maxip"),
    url(r"^nhatnghetinh$", views.NhatNgheTinh.as_view(), name="nhatnghetinh"),
    url(r"^thaygiaothuan$", views.ThayGiaoThuan.as_view(), name="thaygiaothuan"),
    url(r"^cleversun$", views.CleverSun.as_view(), name="cleversun"),
    url(r"^apc$", views.APC.as_view(), name="apc"),
    url(r"^asemlink$", views.ASEM.as_view(), name="asemlink"),
    url(r"^americanaccentcourse$", views.AmericanAccentCourse.as_view(), name="AmericanAccentCourse"),
    url(r"^ayni$", views.Ayni.as_view(), name="ayni"),
    url(r"^bacduong$", views.BacDuong.as_view(), name="bacduong"),
    url(r"^brazil$", views.Brazil.as_view(), name="brazil"),
    # url(r"^bancuaha$", views.BanCuaHa.as_view(), name="bancuaha"),
    url(r"^betteryou$", views.BetterYou.as_view(), name="betteryou"),
    url(r"^chinguyen$", views.ChiNguyen.as_view(), name="chinguyen"),
    url(r"^choimirai$", views.Choimirai.as_view(), name="choimirai"),
    url(r"^cindy$", views.Cindy.as_view(), name="cindy"),
    url(r"^congbui$", views.CongBui.as_view(), name="congbui"),
    url(r"^coquynh$", views.CoQuynh.as_view(), name="coQuynh"),
    # url(r"^danhauer$", views.DanHauer.as_view(), name="danhauer"),
    url(r"^dreamplex$", views.DreamPlex.as_view(), name="dreamplex"),
    url(r"^ee$", views.Phil.as_view(), name="ee"),
    url(r"^e-e-learning$", views.Mutsuo.as_view(), name="e-e-learning"),
    url(r"^eccyl$", views.ECCYL.as_view(), name="eccyl"),
    url(r"^englishvlog$", views.EnglishVlog.as_view(), name="englishvlog"),
    # url(r"^EllieTrangNgo$", views.EllieTrangNgo.as_view(), name="EllieTrangNgo"),
    # url(r"^epower$", views.EPower.as_view(), name="epower"),
    url(r"^fptday$", views.FptDay.as_view(), name="fptday"),
    # url(r"^freeshare$", views.FreeShare.as_view(), name="freeshare"),
    url(r"^habac$", views.HaBac.as_view(), name="habac"),
    url(r"^haotruong$", views.HaoTruong.as_view(), name="haotruong"),
    url(r"^hienho$", views.HienHo.as_view(), name="hienho"),
    url(r"^hoavan$", views.HoaVan.as_view(), name="hoavan"),
    url(r"^hoctienganhnhanh$", views.HocTiengAnhNhanh.as_view(), name="hoctienganhnhanh"),
    url(r"^hoctienganhtrondoi$", views.HocTiengAnhTronDoi.as_view(), name="hoctienganhtrondoi"),
    url(r"^hotrovietluan$", views.VietLuan.as_view(), name="hotrovietluan"),
    # url(r"^huongmysheo$", views.Huongmysheo.as_view(), name="huongmysheo"),
    url(r"^jaxtina$", views.JaxTina.as_view(), name="jaxtina"),
    url(r"^ieltsphucnguyen$", views.PhucNguyen.as_view(), name="ieltsphucnguyen"),
    url(r"^idp$", views.IDP.as_view(), name="idp"),
    url(r"^kennyn$", views.KennyN.as_view(), name="KennyN"),
    url(r"^khuyenhoc$", views.KhuyenHoc.as_view(), name="KhuyenHoc"),
    url(r"^kinyuunikki$", views.Kinyuunikki.as_view(), name="kinyuunikki"),
    url(r"^kevinkien$", views.KevinKien.as_view(), name="kevinkien"),
    url(r"^lekhamart$", views.LeKha.as_view(), name="lekhamart"),
    url(r"^learnwithtom$", views.LearnWithTom.as_view(), name="learnwithtom"),
    url(r"^makeeasieryourlearning$", views.MakeEasierYourLearning.as_view(),
        name="makeeasieryourlearning"),
    url(r"^mailam$", views.MaiLam.as_view(), name="mailam"),
    url(r"^mikaringojuice$", views.MikaringoJuice.as_view(), name="mikaringojuice"),
    url(r"^moonesl$", views.MoonESL.as_view(), name="moonesl"),
    url(r"^mynguyen$", views.MyNguyen.as_view(), name="mynguyen"),
    # url(r"^mysheolivestream$", views.MSLiveStream.as_view(), name="mysheolivestream"),
    url(r"^ngocbach$", views.NgocBach.as_view(), name="ngocbach"),
    url(r"^ngotongminhdat$", views.NgoDat.as_view(), name="ngotongminhdat"),
    url(r"^nhitran$", views.NhiTran.as_view(), name="nhitran"),
    url(r"^nikpeachey$", views.NikPeachey.as_view(), name="NikPeachey"),
    url(r"^openm$", views.OpenM.as_view(), name="openm"),
    url(r"^phatnguyen$", views.PhatNguyen.as_view(), name="phatnguyen"),
    url(r"^phil$", RedirectView.as_view(pattern_name='ee', permanent=True)),
    # url(r"^SamsungVN$", views.SamsungVN.as_view(), name="SamsungVN"),
    url(r"^santabanta$", views.SantaBanta.as_view(), name="santabanta"),
    url(r"^tienganhcothuy$", views.TiengAnhCoThuy.as_view(), name="tienganhcothuy"),
    url(r"^techboxhindi$", views.TechboxHindi.as_view(), name="TechboxHindi"),
    url(r"^seanlaurence$", views.SeanLaurence.as_view(), name="seanlaurence"),
    url(r"^sg$", views.Singapore.as_view(), name="singapore"),
    url(r"^son$", views.Son.as_view(), name="son"),
    url(r"^speakenglishfluently$", views.EnglishFluently.as_view(), name="SpeakEnglishFluently"),
    url(r"^talk2misslan$", views.MissLan.as_view(), name="talk2misslan"),
    url(r"^tienganhsieutoc$", views.SieuToc.as_view(), name="tiengAnhSieuToc"),
    url(r"^thaidinh$", views.ThaiDinh.as_view(), name="thaidinh"),
    url(r"^thanhlam$", views.ThanhLam.as_view(), name="thanhlam"),
    url(r"^thaynamtienganh$", views.ThayNam.as_view(), name="thaynamtienganh"),
    url(r"^tofluency$", views.ToFluency.as_view(), name="tofluency"),
    url(r"^trangdang$", views.TrangDang.as_view(), name="trangdang"),
    url(r"^trucquynh$", views.TrucQuynh.as_view(), name="trucquynh"),
    url(r"^triangleEnglish$", views.TriangleEnglish.as_view(), name="triangleEnglish"),
    url(r"^tuhocIELTS9$", views.IELTS.as_view(), name="tuhocIELTS9"),
    url(r"^clbsv$", views.Clbsv.as_view(), name="clbsv"),
    url(r"^tu-hoc-noi-chuan-giong-my$", views.NoiChuan.as_view(), name="tu-hoc-noi-chuan-giong-my"),
    url(r"^tuvungcotloi$", views.TuVung.as_view(), name="tuvungcotloi"),
    url(r"^ucan$", views.UCAN.as_view(), name="ucan"),
    url(r"^vacc2017$", views.Vacc.as_view(), name="vacc2017"),
    # url(r"^vantran$", views.VanTran.as_view(), name="vantran"),
    url(r"^wao$", views.Wao.as_view(), name="wao"),
    url(r"^welevn$", views.WeleVN.as_view(), name="welevn"),
    url(r"^willielts$", views.Willielts.as_view(), name="willielts"),
    url(r"^hoclieumo$", views.QuynhAnh.as_view(), name="quynhanhvu"),
    # url(r"^yolacamp$", views.YolaCamp.as_view(), name="yolacamp"),

    # Japan holiday promos
    url(r"^appspecialnpl$", views.AppSpecialnpl.as_view(), name="appspecialnpl"),
    url(r"^appspecialnph$", views.AppSpecialnph.as_view(), name="appspecialnph"),
    url(r"^testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),

    # English holiday promos
    url(r"^xmasspecial$", views.XmasSpecial.as_view(), name="appspecial-new"),
    url(r"^appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
    url(r"^appspecial-cd3$", views.AppSpecialCd3.as_view(), name="appspecial-cd3"),
    url(r"^appspecial-cd4$", views.AppSpecialCd4.as_view(), name="appspecial-cd4"),
    url(r"^promembership", views.Promembership.as_view(), name="promembership"),
    url(r"^ceospecial$", views.CEOSpecialEN.as_view(), name="ceospecial-en"),
    url(r"^day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
    # url(r"^elsasupersale$", views.SuperSale.as_view(), name="elsasupersale"),
    url(r"^emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^erg$", views.ERG.as_view(), name="erg"),
    url(r"^holidayspecial$", views.HolidaySpecial.as_view(), name="holidayspecial"),
    url(r"^fbspecial$", views.FacebookEN.as_view(), name="fbspecial-en"),
    url(r"^press$", views.PressVN.as_view(), name="press"),
    url(r"^welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    url(r"^welcomespecial-en$", views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),
    url(r"^lp5-bame", views.FamilyPromotion.as_view(), name="lp5-bame"),

    # VN holiday promos
    url(r"^chuantienganh$", views.LearningEnglish.as_view(), name="chuantienganh"),
    url(r"^appspecial-vn$", views.AppSpecialVN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-vn$", views.CEOSpecialVN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-vn$", views.Day7SpecialVN.as_view(), name="day7special-vn"),
    url(r"^elsasupersale-vn$", views.SuperSaleVN.as_view(), name="elsasupersale-vn"),
    url(r"^emailspecial-vn$", views.EmailSpecialVN.as_view(), name="emailspecial-vn"),
    url(r"^fbspecial-vn$", views.FacebookVN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-vn$", views.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
    # url(r"^singles-vn$", views.SinglesVN.as_view(), name="singles-vn"),
    # url(r"^vietnamstartup$", views.VnStartUp.as_view(), name="vietnamstartup"),
    url(r"^vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
    url(r"^hoctienganhvoiai$", views.LearnWithAI.as_view(), name="hoctienganhvoiai"),
    url(r"^noitienganhvoiai$", views.SpeakWithAI.as_view(), name="noitienganhvoiai"),
    url(r"^op$", views.Adgo.as_view(), name="op"),
    url(r"^op1$", views.OnlinePayment.as_view(), name="onlinepayment1"),
    url(r"^vn$", views.ElsaVN.as_view(), name="vn"),
    url(r"^event$", views.ElsaEvent.as_view(), name="vn"),
    url(r"^vn-special$", views.ElsaVNSPECIAL.as_view(), name="vn-special"),
    url(r"^vn-special-pmax$", views.ElsaVNSPECIALPMAX.as_view(), name="vn-special-pmax"),
    url(r"^vn-special-chin$", views.ElsaVNSPECIALCHIN.as_view(), name="vn-special-chin"),
    url(r"^fbinbox", views.FBInboxEN.as_view(), name="fbinbox"),
    url(r"^vn-pmax$", views.ElsaVNPMax.as_view(), name="vn-pmax"),
    url(r"^vn-at$", views.ElsaVNAT.as_view(), name="vn-at"),
    url(r"^vn-chin$", views.ElsaVNChinMedia.as_view(), name="vn-chin"),
    url(r"^vn-1-year$", views.ElsaVNOneYear.as_view(), name="vn-one-year"),
    url(r"^vn-lifetime$", views.ElsaVNLifetime.as_view(), name="vn-lifetime$"),

    # Old links (redirected)
    url(r"^appspecial-en$", views.AppSpecialEN.as_view(), name="appspecial-vn"),
    url(r"^ceospecial-en$", views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
    url(r"^day7special-en$", views.Day7SpecialEN.as_view(), name="day7special-vn"),
    url(r"^emailspecial-en$", views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
    url(r"^falldeal$", RedirectView.as_view(pattern_name='emailspecial-en', permanent=True)),
    url(r"^fbspecial-en$", views.FacebookEN.as_view(), name="fbspecial-vn"),
    url(r"^holidaySpecial-en$", views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
    url(r"^vipdeal$", RedirectView.as_view(pattern_name='ceospecial-en', permanent=True)),
    url(r"^specialdeal$", RedirectView.as_view(pattern_name='appspecial-en', permanent=True)),

    # google verification
    url(r"^googlec7e62fe3a5ce64c9.html$", views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
    url(r"^googlec54ae7914c848522$", views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),

    url(r"^v2/home", views.Homev2.as_view(), name="v2-home"),
    url(r"^products", views.Products.as_view(), name="v2-product"),
    url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
    url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
    url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
    url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
    url(r"^testzoho", utilities_views.TestZoho.as_view(), name="testzoho"),
    url(r"^not-found", views.Page404View.as_view(), name="not-found"),
    # url(r"^wedding", views.Wedding.as_view(), name="wedding"),
    # url(r"^jp", views.Homev2JA.as_view(), name="jp"),
    url(r'^i18n/', include('django.conf.urls.i18n')),
    url(r"^statistics", utilities_views.Statistics.as_view(), name="statistics"),
    url(r"^check-lead", utilities_views.ChechLead.as_view(), name="check-lead"),
    url(r"^ajax-filters", utilities_views.AjaxFilters.as_view(), name="statistics"),

    # jp-translated pages
    # url(r"^jp$", views.Japan.as_view(), name="appspecial-vn"),
    # url(r"^staging$", views.StagingView.as_view(), name="staging"),

    url(r"^dhl/", include('dhl.urls')),
    url(r"^discount/", include('discount.urls')),
    url(r"^api/", include('api.urls')),
    url(r"^logit", views.Logit.as_view(), name="logit"),
    # ==============ADD MORE URL SEO AUDIT===============
    url(r"^redirect-view", utilities_views.RedirectWebView.as_view(), name="redirect-view"),
    # ==============END==================================
    # ==============ELSA INSTANT===============
    url(r"^elsa-instant", views.ElsaInstantView.as_view(), name="elsa-instant"),
    # ==============END==================================
    url(r"^decemberevent2019", views.WordEventView.as_view(), name="word-event")
]

urlpatterns += i18n_patterns(
    # url(r"^$", lambda _: redirect("/home")),
    url(r"^$", views.Homev2.as_view(), name="home"),
    url(r"^appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
    url(r"^testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),
    url(r"^products", views.Products.as_view(), name="v2-product"),
    url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
    url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
    url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
    url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
    url(r"^about$", views.About.as_view(), name="about"),
    url(_(r"^contact/"), views.Contact.as_view(), name="contact"),
    url(_(r"^promembership/"), views.Promembership.as_view(), name="promembership"),
    url(r"^refund-guide", views.RefundGuide.as_view(), name="refund-guide"),
    url(r"^emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
    url(r"^holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
    url(r"^day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
    url(r"^welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
    url(r"^invite-friend$", views.InviteFriend.as_view(), name="invite-friend"),
    url(r"^elsab2bsolution$", views.LandingPageB2BView.as_view(), name="elsab2bsolution"),
    url(_(r"^product-b2b/"), views.LandingPageB2BView.as_view(), name="product-b2b"),
    url(_(r"^success-stories/"), views.SuccessStories.as_view(), name="success-stories"),
    url(_(r"^about-us/"), views.AboutUs.as_view(), name="about-us"),
    url(_(r"^introduce/"), views.About.as_view(), name="introduce"),
    url(_(r"^career/"), views.Careersv2.as_view(), name="careers"),
    url(_(r"^product-learn-english-elsa-speak/"), views.Products.as_view(), name="product"),
    url(_(r"^faq/"), views.Faqs.as_view(), name="faqs"),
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
