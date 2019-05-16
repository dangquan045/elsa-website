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
# from django.contrib import admin
from elsawebsite import views
from elsawebsite import utilities_views
from django.shortcuts import redirect
from django.views.generic.base import RedirectView

urlpatterns = [
	# url(r'^admin/', admin.site.urls),
	# elsa website pages
	url(r"^home", views.Homev2.as_view(), name="home"),
	url(r"^$", lambda _: redirect("/home")),
	url(r"^about$", views.About.as_view(), name="about"),
	url(r"^(?i)bogo-special$", views.BogoSpecial.as_view(), name="bogo-special"),
	url(r"^contact$", views.Contact.as_view(), name="contact"),
	url(r"^contact-vn$", views.ContactVN.as_view(), name="contact-vn"),
	url(r"^dashboard$", views.Dashboard.as_view(), name="dashboard"),
	url(r"^login$", views.LoginView.as_view(), name="login"),
	url(r"^passwordReset$", views.resetPassword, name="passwordReset"),
	url(r"^reset-password$", views.ResetPassView.as_view(), name="reset-password"),

	url(r"^paypal1$", views.PayPal.as_view(), name="paypal1"),
	url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
	url(r"^privacy-vn$", views.PrivacyViView.as_view(), name="privacy"),
	url(r"^redeem$", views.RedeemVoucherView.as_view(), name="redeem"),
	url(r"^signup$", views.SignUp.as_view(), name="signUp"),
	url(r"^sitemap.xml$", views.sitemap, name="sitemap"),

	url(r"^terms$", views.TermsView.as_view(), name="terms"),
	url(r"^terms-vn$", views.TermsViView.as_view(), name="terms"),
	url(r"^test$", views.Test.as_view(), name="test"),
	url(r"^thankyou$", views.RegularPayment.as_view(), name="thankyou"),
	url(r"^unsubscribe$", views.unsubscribe, name="unsubscribe"),

	# UTILITIES
	url(r"^zoho$", utilities_views.Zoho.as_view(), name="zoho"),
	url(r"^giaohang$", utilities_views.GiaoHang.as_view(), name="giaohang"),
	url(r"^updateshipment$", utilities_views.UpdateShipment.as_view(), name="updateshipment"),
	url(r"^payment$", utilities_views.Payment.as_view(), name="payment"),
	url(r"^payment1$", utilities_views.Payment.as_view(), name="payment1"),
	url(r"^payment2$", utilities_views.Payment.as_view(), name="payment2"),
	url(r"^payment5$", utilities_views.Payment.as_view(), name="payment5"),
	url(r"^payment-vn-1-year$", utilities_views.Payment.as_view(), name="payment-one-year"),
	url(r"^payment-vn-lifetime$", utilities_views.Payment.as_view(), name="payment-lifetime"),
	url(r"^payment_pmax$", utilities_views.Payment.as_view(), name="payment_pmax"),
	url(r"^vn-special-payment-pmax$", utilities_views.Payment.as_view(), name="vn-special-payment-pmax"),
	url(r"^payment_chin$", utilities_views.Payment.as_view(), name="payment_chin"),
	url(r"^vn-special-payment-chin$", utilities_views.Payment.as_view(), name="vn-special-payment-pmax"),
	url(r"^payment_at$", utilities_views.Payment.as_view(), name="payment_at"),

	# JOB LISTINGS
	url(r"^(?i)backend$", views.Backend.as_view(), name="backend"),
	url(r"^(?i)devops$", views.DevOps.as_view(), name="devops"),
	url(r"^(?i)qa-engineer$", views.QAEngineer.as_view(), name="qa-engineer"),
	url(r"^(?i)seniorios$", views.SeniorIOS.as_view(), name="seniorios"),
	url(r"^(?i)ios$", views.IOS.as_view(), name="ios"),
	url(r"^(?i)vp$", views.VP.as_view(), name="vp"),
	url(r"^(?i)ssp$", views.SSP.as_view(), name="ssp"),
	url(r"^(?i)sp$", views.SP.as_view(), name="sp"),
	url(r"^(?i)jp-country-manager$", views.JPCountryManager.as_view(), name="jp-country-manager"),
	url(r"^(?i)juniorbackend$", views.JuniorBackend.as_view(), name="juniorbackend"),
	url(r"^(?i)juniorfrontend$", views.JuniorFrontend.as_view(), name="juniorfrontend"),
	url(r"^(?i)seniordesigner$", views.SeniorDesigner.as_view(), name="seniordesigner"),
	url(r"^(?i)integrationandroid$", views.IntegrationAndroid.as_view(), name="integrationandroid"),
	url(r"^(?i)integrationbackend$", views.IntegrationBackend.as_view(), name="integrationbackend"),
	url(r"^(?i)fullstack$", views.FullStack.as_view(), name="fullstack"),
	url(r"^(?i)performance-marketing$", views.PerformanceMarketing.as_view(), name="performance-marketing"),
	url(r"^(?i)brand-communication$", views.BrandCommunication.as_view(), name="brand-communication"),
	url(r"^(?i)telesales-executive$", views.TelesalesExec.as_view(), name="telesales-executive"),

	# Influencers
	url(r"^(?i)aesla$", views.Aesla.as_view(), name="aesla"),
	url(r"^(?i)maxip$", views.MaxIP.as_view(), name="maxip"),
	url(r"^(?i)cleversun$", views.CleverSun.as_view(), name="cleversun"),
	url(r"^(?i)apc$", views.APC.as_view(), name="apc"),
	url(r"^(?i)asemlink$", views.ASEM.as_view(), name="asemlink"),
	url(r"^(?i)AmericanAccentCourse$", views.AmericanAccentCourse.as_view(), name="AmericanAccentCourse"),
	url(r"^(?i)ayni$", views.Ayni.as_view(), name="ayni"),
	url(r"^(?i)bacduong$", views.BacDuong.as_view(), name="bacduong"),
	url(r"^(?i)brazil$", views.Brazil.as_view(), name="brazil"),
	# url(r"^bancuaha$", views.BanCuaHa.as_view(), name="bancuaha"),
	url(r"^(?i)betteryou$", views.BetterYou.as_view(), name="betteryou"),
	url(r"^(?i)chinguyen$", views.ChiNguyen.as_view(), name="chinguyen"),
	url(r"^(?i)choimirai$", views.Choimirai.as_view(), name="choimirai"),
	url(r"^(?i)cindy$", views.Cindy.as_view(), name="cindy"),
	url(r"^(?i)congbui$", views.CongBui.as_view(), name="congbui"),
	url(r"^(?i)coQuynh$", views.CoQuynh.as_view(), name="coQuynh"),
	# url(r"^danhauer$", views.DanHauer.as_view(), name="danhauer"),
	url(r"^(?i)dreamplex$", views.DreamPlex.as_view(), name="dreamplex"),
	url(r"^(?i)ee$", views.Phil.as_view(), name="ee"),
	url(r"^(?i)e-e-learning$", views.Mutsuo.as_view(), name="e-e-learning"),
	url(r"^(?i)eccyl$", views.ECCYL.as_view(), name="eccyl"),
	# url(r"^(?i)EllieTrangNgo$", views.EllieTrangNgo.as_view(), name="EllieTrangNgo"),
	# url(r"^(?i)epower$", views.EPower.as_view(), name="epower"),
	url(r"^(?i)fptday$", views.FptDay.as_view(), name="fptday"),
	url(r"^(?i)freeshare$", views.FreeShare.as_view(), name="freeshare"),
	url(r"^(?i)habac$", views.HaBac.as_view(), name="habac"),
	url(r"^(?i)haotruong$", views.HaoTruong.as_view(), name="haotruong"),
	url(r"^(?i)hienho$", views.HienHo.as_view(), name="hienho"),
	url(r"^(?i)hoavan$", views.HoaVan.as_view(), name="hoavan"),
	url(r"^(?i)hoctienganhnhanh$", views.HocTiengAnhNhanh.as_view(), name="hoctienganhnhanh"),
	# url(r"^(?i)hoctuvungcotloi$", views.TuVung.as_view(), name="hoctuvungcotloi"),
	# url(r"^(?i)huongmysheo$", views.Huongmysheo.as_view(), name="huongmysheo"),
	url(r"^(?i)jaxtina$", views.JaxTina.as_view(), name="jaxtina"),
	url(r"^(?i)ieltsphucnguyen$", views.PhucNguyen.as_view(), name="ieltsphucnguyen"),
	url(r"^(?i)idp$", views.IDP.as_view(), name="idp"),
	url(r"^(?i)KennyN$", views.KennyN.as_view(), name="KennyN"),
	url(r"^(?i)KhuyenHoc$", views.KhuyenHoc.as_view(), name="KhuyenHoc"),
	url(r"^(?i)kinyuunikki$", views.Kinyuunikki.as_view(), name="kinyuunikki"),
	url(r"^(?i)kevinkien$", views.KevinKien.as_view(), name="kevinkien"),
	url(r"^(?i)learnwithtom$", views.LearnWithTom.as_view(), name="learnwithtom"),
	url(r"^(?i)makeeasieryourlearning$", views.MakeEasierYourLearning.as_view(), name="makeeasieryourlearning"),
	url(r"^(?i)mailam$", views.MaiLam.as_view(), name="mailam"),
	url(r"^(?i)mikaringojuice$", views.MikaringoJuice.as_view(), name="mikaringojuice"),
	url(r"^(?i)moonesl$", views.MoonESL.as_view(), name="moonesl"),
	url(r"^(?i)mynguyen$", views.MyNguyen.as_view(), name="mynguyen"),
	# url(r"^(?i)mysheolivestream$", views.MSLiveStream.as_view(), name="mysheolivestream"),
	url(r"^(?i)ngocbach$", views.NgocBach.as_view(), name="ngocbach"),
	url(r"^(?i)nhitran$", views.NhiTran.as_view(), name="nhitran"),
	url(r"^(?i)NikPeachey$", views.NikPeachey.as_view(), name="NikPeachey"),
	url(r"^(?i)openm$", views.OpenM.as_view(), name="openm"),
	url(r"^(?i)phatnguyen$", views.PhatNguyen.as_view(), name="phatnguyen"),
	url(r"^(?i)phil$",  RedirectView.as_view(pattern_name='ee', permanent=True)),
	# url(r"^SamsungVN$", views.SamsungVN.as_view(), name="SamsungVN"),
	url(r"^(?i)santabanta$", views.SantaBanta.as_view(), name="santabanta"),
	url(r"^(?i)seanlaurence$", views.SeanLaurence.as_view(), name="seanlaurence"),
	url(r"^(?i)son$", views.Son.as_view(), name="son"),
	url(r"^(?i)SpeakEnglishFluently$", views.EnglishFluently.as_view(), name="SpeakEnglishFluently"),
	url(r"^(?i)talk2misslan$", views.MissLan.as_view(), name="talk2misslan"),
	url(r"^(?i)tiengAnhSieuToc$", views.SieuToc.as_view(), name="tiengAnhSieuToc"),
	url(r"^(?i)thaidinh$", views.ThaiDinh.as_view(), name="thaidinh"),
	url(r"^(?i)thanhlam$", views.ThanhLam.as_view(), name="thanhlam"),
	url(r"^(?i)thaynamtienganh$", views.ThayNam.as_view(), name="thaynamtienganh"),
	url(r"^(?i)tofluency$", views.ToFluency.as_view(), name="tofluency"),
	url(r"^(?i)trangdang$", views.TrangDang.as_view(), name="trangdang"),
	url(r"^(?i)trucquynh$", views.TrucQuynh.as_view(), name="trucquynh"),
	url(r"^(?i)triangleEnglish$", views.TriangleEnglish.as_view(), name="triangleEnglish"),
	url(r"^(?i)tuhocIELTS9$", views.IELTS.as_view(), name="tuhocIELTS9"),
	url(r"^(?i)clbsv$", views.Clbsv.as_view(), name="clbsv"),
	url(r"^(?i)tu-hoc-noi-chuan-giong-my$", views.NoiChuan.as_view(), name="tu-hoc-noi-chuan-giong-my"),
	url(r"^(?i)tuvungcotloi$", views.TuVung.as_view(), name="tuvungcotloi"),
	url(r"^(?i)ucan$", views.UCAN.as_view(), name="ucan"),
	url(r"^(?i)vacc2017$", views.Vacc.as_view(), name="vacc2017"),
	# url(r"^(?i)vantran$", views.VanTran.as_view(), name="vantran"),
	url(r"^(?i)wao$", views.Wao.as_view(), name="wao"),
	url(r"^(?i)welevn$", views.WeleVN.as_view(), name="welevn"),
	url(r"^(?i)willielts$", views.Willielts.as_view(), name="willielts"),
	# url(r"^(?i)yolacamp$", views.YolaCamp.as_view(), name="yolacamp"),

	# Japan holiday promos
	url(r"^(?i)appspecialnpl$", views.AppSpecialnpl.as_view(), name="appspecialnpl"),
	url(r"^(?i)appspecialnph$", views.AppSpecialnph.as_view(), name="appspecialnph"),
	url(r"^(?i)testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),

	# English holiday promos
	url(r"^(?i)xmasSpecial$", views.XmasSpecial.as_view(), name="appspecial-new"),
	url(r"^(?i)appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
	url(r"^(?i)promembership", views.Promembership.as_view(), name="promembership"),
	url(r"^(?i)ceospecial$", views.CEOSpecialEN.as_view(), name="ceospecial-en"),
	url(r"^(?i)day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
	# url(r"^(?i)elsasupersale$", views.SuperSale.as_view(), name="elsasupersale"),
	url(r"^(?i)emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
	url(r"^(?i)holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
	url(r"^(?i)fbspecial$", views.FacebookEN.as_view(), name="fbspecial-en"),
	url(r"^(?i)press$", views.PressVN.as_view(), name="press"),
	url(r"^(?i)welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
	url(r"^(?i)welcomespecial-en$", views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),
	url(r"^(?i)lp5-bame", views.FamilyPromotion.as_view(), name="lp5-bame"),

	# VN holiday promos
	url(r"^(?i)appspecial-vn$", views.AppSpecialVN.as_view(), name="appspecial-vn"),
	url(r"^(?i)ceospecial-vn$", views.CEOSpecialVN.as_view(), name="ceospecial-vn"),
	url(r"^(?i)day7special-vn$", views.Day7SpecialVN.as_view(), name="day7special-vn"),
	url(r"^(?i)elsasupersale-vn$", views.SuperSaleVN.as_view(), name="elsasupersale-vn"),
	url(r"^(?i)emailspecial-vn$", views.EmailSpecialVN.as_view(), name="emailspecial-vn"),
	url(r"^(?i)fbspecial-vn$", views.FacebookVN.as_view(), name="fbspecial-vn"),
	url(r"^(?i)holidaySpecial-vn$", views.HolidaySpecialVN.as_view(), name="holidaySpecial-vn"),
	# url(r"^(?i)singles-vn$", views.SinglesVN.as_view(), name="singles-vn"),
	# url(r"^vietnamstartup$", views.VnStartUp.as_view(), name="vietnamstartup"),
	url(r"^(?i)vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
	url(r"^(?i)vn$", views.ElsaVN.as_view(), name="vn"),
	url(r"^(?i)vn-special$", views.ElsaVNSPECIAL.as_view(), name="vn-special"),
	url(r"^(?i)vn-special-pmax$", views.ElsaVNSPECIALPMAX.as_view(), name="vn-special-pmax"),
	url(r"^(?i)vn-special-chin$", views.ElsaVNSPECIALCHIN.as_view(), name="vn-special-chin"),
	url(r"^(?i)fbinbox", views.FBInboxEN.as_view(), name="fbinbox"),
	url(r"^(?i)vn-pmax$", views.ElsaVNPMax.as_view(), name="vn-pmax"),
	url(r"^(?i)vn-at$", views.ElsaVNAT.as_view(), name="vn-at"),
	url(r"^(?i)vn-chin$", views.ElsaVNChinMedia.as_view(), name="vn-chin"),
	url(r"^(?i)vn-1-year$", views.ElsaVNOneYear.as_view(), name="vn-one-year"),
	url(r"^(?i)vn-lifetime$", views.ElsaVNLifetime.as_view(), name="vn-lifetime$"),


	# Old links (redirected)
	url(r"^(?i)appspecial-en$", views.AppSpecialEN.as_view(), name="appspecial-vn"),
	url(r"^(?i)ceospecial-en$", views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
	url(r"^(?i)day7special-en$", views.Day7SpecialEN.as_view(), name="day7special-vn"),
	url(r"^(?i)emailspecial-en$", views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
	url(r"^(?i)falldeal$", RedirectView.as_view(pattern_name='emailspecial-en', permanent=True)),
	url(r"^(?i)fbspecial-en$", views.FacebookEN.as_view(), name="fbspecial-vn"),
	url(r"^(?i)holidaySpecial-en$", views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
	url(r"^(?i)vipdeal$", RedirectView.as_view(pattern_name='ceospecial-en', permanent=True)),
	url(r"^(?i)specialdeal$", RedirectView.as_view(pattern_name='appspecial-en', permanent=True)),

	# google verification
	url(r"^googlec7e62fe3a5ce64c9.html$", views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
	url(r"^googlec54ae7914c848522$", views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),


	url(r"^ajax-payment", utilities_views.AjaxPayment.as_view(), name="ajax-payment"),

	url(r"^v2/home", views.Homev2.as_view(), name="v2-home"),
	url(r"^products", views.Products.as_view(), name="v2-product"),
	url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
	url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
	url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
	url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
	url(r"^testzoho", utilities_views.TestZoho.as_view(), name="testzoho"),
	# url(r"^home", views.Homev2.as_view(), name="home"),
	# url(r"^wedding", views.Wedding.as_view(), name="wedding"),
	# url(r"^jp", views.Homev2JA.as_view(), name="jp"),
	url(r'^i18n/', include('django.conf.urls.i18n')),
	url(r"^statistics", utilities_views.Statistics.as_view(), name="statistics"),
	url(r"^ajax-filters", utilities_views.AjaxFilters.as_view(), name="statistics"),
	url(r"^check-payment", utilities_views.CheckPayment.as_view(), name="check-payment"),
	# jp-translated pages
	# url(r"^(?i)jp$", views.Japan.as_view(), name="appspecial-vn"),
	# url(r"^staging$", views.StagingView.as_view(), name="staging"),

	url(r"^dhl/", include('dhl.urls'))
]

urlpatterns += i18n_patterns(
	url(r"^$", lambda _: redirect("/home")),
	url(r"^home", views.Homev2.as_view(), name="home"),
	url(r"^(?i)appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
	url(r"^(?i)testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),
	url(r"^products", views.Products.as_view(), name="v2-product"),
	url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
	url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
	url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
	url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
	url(r"^about$", views.About.as_view(), name="about"),
	url(r"^contact$", views.Contact.as_view(), name="contact"),
	url(r"^(?i)promembership", views.Promembership.as_view(), name="promembership"),
	url(r"^(?i)refund-guide", views.RefundGuide.as_view(), name="refund-guide"),
	url(r"^(?i)emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
	url(r"^(?i)holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
	url(r"^(?i)day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
	url(r"^(?i)welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
	url(r"^(?i)invite-friend$", views.InviteFriend.as_view(), name="invite-friend"),
)
