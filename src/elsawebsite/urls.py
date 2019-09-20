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
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.conf import settings
from django.views.generic.base import RedirectView

urlpatterns = [
	# url(r'^admin/', admin.site.urls),
	# elsa website pages
	url(r"^home", views.Homev2.as_view(), name="home"),
	url(r"^$", lambda _: redirect("/home")),
	url(r"^about$", views.About.as_view(), name="about"),
	url(r"^bogo-special$", views.BogoSpecial.as_view(), name="bogo-special"),
	url(r"^contact$", views.Contact.as_view(), name="contact"),
	url(r"^contact-vn$", views.ContactVN.as_view(), name="contact-vn"),
	url(r"^dashboard$", views.Dashboard.as_view(), name="dashboard"),
	url(r"^login$", views.LoginView.as_view(), name="login"),
	url(r"^passwordReset$", views.resetPassword, name="passwordReset"),
	url(r"^reset-password$", views.ResetPassView.as_view(), name="reset-password"),

	url(r"^paypal1$", views.PayPal.as_view(), name="paypal1"),
	url(r"^payoo$", views.Payoo.as_view(), name="payoo"),
	url(r"^notify_payoo$", views.Payoo.as_view(), name="payoo"),
	url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
	url(r"^privacy-vn$", views.PrivacyViView.as_view(), name="privacy"),
	url(r"^redeem$", views.RedeemVoucherView.as_view(), name="redeem"),
	url(r"^signup$", views.SignUp.as_view(), name="signUp"),
	url(r"^sitemap.xml$", views.sitemap, name = "sitemap"),
	
	#site map lang
	url(r"^sitemap-vi.xml$", views.sitemap_vi, name = "sitemap-vi"),
	url(r"^sitemap-en.xml$", views.sitemap_en, name = "sitemap-en"),
	url(r"^sitemap-ja.xml$", views.sitemap_ja, name="sitemap-ja"),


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
	url(r"^payment-test$", utilities_views.PaymentTest.as_view(), name="payment-test"),
	url(r"^payment2$", utilities_views.Payment.as_view(), name="payment2"),
	url(r"^payment5$", utilities_views.Payment.as_view(), name="payment5"),
	url(r"^payment-a", utilities_views.PaymentNew.as_view(), name="payment-a"),
	url(r"^payment-b", utilities_views.PaymentNew.as_view(), name="payment-b"),
	url(r"^payment-c", utilities_views.PaymentNew.as_view(), name="payment-c"),
	url(r"^payment-instapage", utilities_views.PaymentNew.as_view(), name="payment-instapage"),
	url(r"^payment-vn-1-year$", utilities_views.Payment.as_view(), name="payment-one-year"),
	url(r"^payment-vn-lifetime$", utilities_views.Payment.as_view(), name="payment-lifetime"),
	url(r"^payment_pmax$", utilities_views.Payment.as_view(), name="payment_pmax"),
	url(r"^vn-special-payment-pmax$", utilities_views.Payment.as_view(), name="vn-special-payment-pmax"),
	url(r"^payment_chin$", utilities_views.Payment.as_view(), name="payment_chin"),
	url(r"^vn-special-payment-chin$", utilities_views.Payment.as_view(), name="vn-special-payment-pmax"),
	url(r"^payment_at$", utilities_views.Payment.as_view(), name="payment_at"),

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
	url(r"^cleversun$", views.CleverSun.as_view(), name="cleversun"),
	url(r"^apc$", views.APC.as_view(), name="apc"),
	url(r"^asemlink$", views.ASEM.as_view(), name="asemlink"),
	url(r"^AmericanAccentCourse$", views.AmericanAccentCourse.as_view(), name="AmericanAccentCourse"),
	url(r"^ayni$", views.Ayni.as_view(), name="ayni"),
	url(r"^bacduong$", views.BacDuong.as_view(), name="bacduong"),
	url(r"^brazil$", views.Brazil.as_view(), name="brazil"),
	# url(r"^bancuaha$", views.BanCuaHa.as_view(), name="bancuaha"),
	url(r"^betteryou$", views.BetterYou.as_view(), name="betteryou"),
	url(r"^chinguyen$", views.ChiNguyen.as_view(), name="chinguyen"),
	url(r"^choimirai$", views.Choimirai.as_view(), name="choimirai"),
	url(r"^cindy$", views.Cindy.as_view(), name="cindy"),
	url(r"^congbui$", views.CongBui.as_view(), name="congbui"),
	url(r"^coQuynh$", views.CoQuynh.as_view(), name="coQuynh"),
	# url(r"^danhauer$", views.DanHauer.as_view(), name="danhauer"),
	url(r"^dreamplex$", views.DreamPlex.as_view(), name="dreamplex"),
	url(r"^ee$", views.Phil.as_view(), name="ee"),
	url(r"^e-e-learning$", views.Mutsuo.as_view(), name="e-e-learning"),
	url(r"^eccyl$", views.ECCYL.as_view(), name="eccyl"),
	url(r"^englishvlog$", views.EnglishVlog.as_view(), name="englishvlog"),
	# url(r"^EllieTrangNgo$", views.EllieTrangNgo.as_view(), name="EllieTrangNgo"),
	# url(r"^epower$", views.EPower.as_view(), name="epower"),
	url(r"^fptday$", views.FptDay.as_view(), name="fptday"),
	url(r"^freeshare$", views.FreeShare.as_view(), name="freeshare"),
	url(r"^habac$", views.HaBac.as_view(), name="habac"),
	url(r"^haotruong$", views.HaoTruong.as_view(), name="haotruong"),
	url(r"^hienho$", views.HienHo.as_view(), name="hienho"),
	url(r"^hoavan$", views.HoaVan.as_view(), name="hoavan"),
	url(r"^hoctienganhnhanh$", views.HocTiengAnhNhanh.as_view(), name="hoctienganhnhanh"),
	# url(r"^hoctuvungcotloi$", views.TuVung.as_view(), name="hoctuvungcotloi"),
	# url(r"^huongmysheo$", views.Huongmysheo.as_view(), name="huongmysheo"),
	url(r"^jaxtina$", views.JaxTina.as_view(), name="jaxtina"),
	url(r"^ieltsphucnguyen$", views.PhucNguyen.as_view(), name="ieltsphucnguyen"),
	url(r"^idp$", views.IDP.as_view(), name="idp"),
	url(r"^KennyN$", views.KennyN.as_view(), name="KennyN"),
	url(r"^KhuyenHoc$", views.KhuyenHoc.as_view(), name="KhuyenHoc"),
	url(r"^kinyuunikki$", views.Kinyuunikki.as_view(), name="kinyuunikki"),
	url(r"^kevinkien$", views.KevinKien.as_view(), name="kevinkien"),
	url(r"^learnwithtom$", views.LearnWithTom.as_view(), name="learnwithtom"),
	url(r"^makeeasieryourlearning$", views.MakeEasierYourLearning.as_view(), name="makeeasieryourlearning"),
	url(r"^mailam$", views.MaiLam.as_view(), name="mailam"),
	url(r"^mikaringojuice$", views.MikaringoJuice.as_view(), name="mikaringojuice"),
	url(r"^moonesl$", views.MoonESL.as_view(), name="moonesl"),
	url(r"^mynguyen$", views.MyNguyen.as_view(), name="mynguyen"),
	# url(r"^mysheolivestream$", views.MSLiveStream.as_view(), name="mysheolivestream"),
	url(r"^ngocbach$", views.NgocBach.as_view(), name="ngocbach"),
	url(r"^nhitran$", views.NhiTran.as_view(), name="nhitran"),
	url(r"^NikPeachey$", views.NikPeachey.as_view(), name="NikPeachey"),
	url(r"^openm$", views.OpenM.as_view(), name="openm"),
	url(r"^phatnguyen$", views.PhatNguyen.as_view(), name="phatnguyen"),
	url(r"^phil$",  RedirectView.as_view(pattern_name='ee', permanent=True)),
	# url(r"^SamsungVN$", views.SamsungVN.as_view(), name="SamsungVN"),
	url(r"^santabanta$", views.SantaBanta.as_view(), name="santabanta"),
	url(r"^seanlaurence$", views.SeanLaurence.as_view(), name="seanlaurence"),
	url(r"^son$", views.Son.as_view(), name="son"),
	url(r"^SpeakEnglishFluently$", views.EnglishFluently.as_view(), name="SpeakEnglishFluently"),
	url(r"^talk2misslan$", views.MissLan.as_view(), name="talk2misslan"),
	url(r"^tiengAnhSieuToc$", views.SieuToc.as_view(), name="tiengAnhSieuToc"),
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
	# url(r"^yolacamp$", views.YolaCamp.as_view(), name="yolacamp"),

	# Japan holiday promos
	url(r"^appspecialnpl$", views.AppSpecialnpl.as_view(), name="appspecialnpl"),
	url(r"^appspecialnph$", views.AppSpecialnph.as_view(), name="appspecialnph"),
	url(r"^testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),

	# English holiday promos
	url(r"^xmasSpecial$", views.XmasSpecial.as_view(), name="appspecial-new"),
	url(r"^appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
	url(r"^promembership", views.Promembership.as_view(), name="promembership"),
	url(r"^ceospecial$", views.CEOSpecialEN.as_view(), name="ceospecial-en"),
	url(r"^day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
	# url(r"^elsasupersale$", views.SuperSale.as_view(), name="elsasupersale"),
	url(r"^emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
	url(r"^holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
	url(r"^fbspecial$", views.FacebookEN.as_view(), name="fbspecial-en"),
	url(r"^press$", views.PressVN.as_view(), name="press"),
	url(r"^welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
	url(r"^welcomespecial-en$", views.WelcomeSpecialEN.as_view(), name="welcomespecial-en"),
	url(r"^lp5-bame", views.FamilyPromotion.as_view(), name="lp5-bame"),

	# VN holiday promos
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
	url(r"^vn$", views.ElsaVN.as_view(), name="vn"),
	url(r"^vn-test$", views.ElsaVNTest.as_view(), name="vn"),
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
	# url(r"^jp$", views.Japan.as_view(), name="appspecial-vn"),
	# url(r"^staging$", views.StagingView.as_view(), name="staging"),
]

urlpatterns += i18n_patterns(
	url(r"^$", lambda _: redirect("/home")),
	url(r"^home", views.Homev2.as_view(), name="home"),
	url(r"^appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
	url(r"^testappspecial$", views.TestAppSpecial.as_view(), name="TestAppSpecial"),
	url(r"^products", views.Products.as_view(), name="v2-product"),
	url(r"^v2/about", views.Aboutv2.as_view(), name="v2-about"),
	url(r"^v2/contact", views.Contactv2.as_view(), name="v2-contact"),
	url(r"^careers", views.Careersv2.as_view(), name="v2-careers"),
	url(r"^faqs", views.Faqs.as_view(), name="v2-faqs"),
	url(r"^about$", views.About.as_view(), name="about"),
	url(r"^contact$", views.Contact.as_view(), name="contact"),
	url(r"^promembership", views.Promembership.as_view(), name="promembership"),
	url(r"^refund-guide", views.RefundGuide.as_view(), name="refund-guide"),
	url(r"^emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
	url(r"^holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
	url(r"^day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
	url(r"^welcomespecial$", views.WelcomeSpecialEN.as_view(), name="welcomespecial"),
	url(r"^invite-friend$", views.InviteFriend.as_view(), name="invite-friend"),
) + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
