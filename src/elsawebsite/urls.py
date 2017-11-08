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
from django.conf.urls import url
# from django.contrib import admin
from elsawebsite import views
from django.shortcuts import redirect
from django.views.generic.base import RedirectView
# from django.contrib.gis.geoip2 import GeoIP2

# check IP Address
# g = GeoIP2()
# g.country

urlpatterns = [
	# url(r'^admin/', admin.site.urls),
	# elsa website pages
	url(r"^$", lambda _: redirect("/home")),
	url(r"^terms$", views.TermsView.as_view(), name="terms"),
	url(r"^privacy$", views.PrivacyView.as_view(), name="privacy"),
	url(r"^login$", views.LoginView.as_view(), name="login"),
	url(r"^redeem$", views.RedeemVoucherView.as_view(), name="redeem"),
	url(r"^signup$", views.SignUp.as_view(), name="signUp"),
	url(r"^passwordReset$", views.resetPassword, name="passwordReset"),
	url(r"^test$", views.test, name="test"),
	url(r"^sitemap.xml$", views.sitemap, name="sitemap"),
	url(r"^unsubscribe$", views.unsubscribe, name="unsubscribe"),
	url(r"^dashboard$", views.Dashboard.as_view(), name="dashboard"),

	#JOBS
	url(r"^(?i)seniorios$", views.SeniorIOS.as_view(), name="seniorios"),
	url(r"^(?i)vp$", views.VP.as_view(), name="vp"),
	url(r"^(?i)ssp$", views.SSP.as_view(), name="ssp"),
	url(r"^(?i)sp$", views.SP.as_view(), name="sp"),
	url(r"^(?i)juniorbackend$", views.JuniorBackend.as_view(), name="juniorbackend"),
	url(r"^(?i)juniorfrontend$", views.JuniorFrontend.as_view(), name="juniorfrontend"),

	# Influencers
	url(r"^hoavan$", views.HoaVan.as_view(), name="hoavan"),
	url(r"^thaidinh$", views.ThaiDinh.as_view(), name="thaidinh"),
	url(r"^danhauer$", views.DanHauer.as_view(), name="danhauer"),
	url(r"^about$", views.About.as_view(), name="about"),
	url(r"^contact$", views.Contact.as_view(), name="contact"),
	url(r"^huongmysheo$", views.Huongmysheo.as_view(), name="huongmysheo"),
	url(r"^(?i)coQuynh$", views.CoQuynh.as_view(), name="coQuynh"),
	url(r"^SamsungVN$", views.SamsungVN.as_view(), name="SamsungVN"),
	url(r"^(?i)EllieTrangNgo$", views.EllieTrangNgo.as_view(), name="EllieTrangNgo"),
	url(r"^vantran$", views.VanTran.as_view(), name="vantran"),
	url(r"^childrenday$", views.DiscountWeek.as_view(), name="childrenday"),
	url(r"^bacduong$", views.BacDuong.as_view(), name="bacduong"),
	url(r"^fptday$", views.FptDay.as_view(), name="fptday"),
	url(r"^(?i)triangleEnglish$", views.TriangleEnglish.as_view(), name="triangleEnglish"),
	url(r"^moonesl$", views.MoonESL.as_view(), name="moonesl"),
	url(r"^KennyN$", views.KennyN.as_view(), name="KennyN"),
	url(r"^tuhocIELTS9$", views.IELTS.as_view(), name="tuhocIELTS9"),
	url(r"^talk2misslan$", views.MissLan.as_view(), name="talk2misslan"),
	url(r"^ucan$", views.UCAN.as_view(), name="ucan"),
	url(r"^hoctuvungcotloi$", views.TuVung.as_view(), name="hoctuvungcotloi"),
	url(r"^tiengAnhSieuToc$", views.SieuToc.as_view(), name="tiengAnhSieuToc"),
	url(r"^cindy$", views.Cindy.as_view(), name="cindy"),
	url(r"^elsa-vn$", views.ElsaVN.as_view(), name="elsa-vn"),
	url(r"^tu-hoc-noi-chuan-giong-my$", views.NoiChuan.as_view(), name="tu-hoc-noi-chuan-giong-my"),
	url(r"^vietnamstartup$", views.VnStartUp.as_view(), name="vietnamstartup"),
	url(r"^bancuaha$", views.BanCuaHa.as_view(), name="bancuaha"),
	url(r"^(?i)SpeakEnglishFluently$", views.EnglishFluently.as_view(), name="SpeakEnglishFluently"),
	url(r"^(?i)AmericanAccentCourse$", views.AmericanAccentCourse.as_view(), name="AmericanAccentCourse"),
	url(r"^(?i)vacc2017$", views.Vacc.as_view(), name="vacc2017"),
	url(r"^(?i)yolacamp$", views.YolaCamp.as_view(), name="yolacamp"),
	url(r"^(?i)fullstack$", views.FullStack.as_view(), name="fullstack"),
	url(r"^(?i)kevinkien$", views.KevinKien.as_view(), name="kevinkien"),
	url(r"^(?i)aesla$", views.Aesla.as_view(), name="aesla"),
	url(r"^(?i)willielts$", views.Willielts.as_view(), name="willielts"),
	url(r"^(?i)mysheolivestream$", views.MSLiveStream.as_view(), name="mysheolivestream"),
	url(r"^(?i)trangdang$", views.TrangDang.as_view(), name="trangdang"),
	url(r"^(?i)nhitran$", views.NhiTran.as_view(), name="nhitran"),
	url(r"^(?i)hienho$", views.HienHo.as_view(), name="hienho"),
	url(r"^(?i)thanhlam$", views.ThanhLam.as_view(), name="thanhlam"),
	url(r"^(?i)mynguyen$", views.MyNguyen.as_view(), name="mynguyen"),
	url(r"^(?i)chinguyen$", views.ChiNguyen.as_view(), name="chinguyen"),
	url(r"^(?i)haotruong$", views.HaoTruong.as_view(), name="haotruong"),
	url(r"^(?i)congbui$", views.CongBui.as_view(), name="congbui"),
	url(r"^(?i)openm$", views.OpenM.as_view(), name="openm"),
	url(r"^(?i)onlinefriday$", views.OnlineFriday.as_view(), name="onlinefriday"),
	url(r"^(?i)choimirai$", views.Choimirai.as_view(), name="choimirai"),
	url(r"^(?i)NikPeachey$", views.NikPeachey.as_view(), name="NikPeachey"),
	url(r"^(?i)thaynamtienganh$", views.ThayNam.as_view(), name="thaynamtienganh"),

	# English holiday promos
	url(r"^(?i)holidaySpecial$", views.HolidaySpecial.as_view(), name="holidaySpecial"),
	url(r"^(?i)fbspecial$", views.FacebookEN.as_view(), name="fbspecial-en"),
	url(r"^(?i)ceospecial$", views.CEOSpecialEN.as_view(), name="ceospecial-en"),
	url(r"^(?i)emailspecial$", views.EmailSpecialEN.as_view(), name="emailspecial-en"),
	url(r"^(?i)appspecial$", views.AppSpecialEN.as_view(), name="appspecial-en"),
	url(r"^(?i)day7special$", views.Day7SpecialEN.as_view(), name="day7special-en"),
	url(r"^(?i)welcomespecial$", views.WelcomeSpecialEN.as_view(), name="day7special-en"),
	url(r"^(?i)student$", views.Student.as_view(), name="student"),
	url(r"^(?i)discount$", views.Discount.as_view(), name="discount"),
	url(r"^lifetimediscount$", views.LifetimeDiscount.as_view(), name="lifetimediscount"),
	url(r"^(?i)promote$", views.Promote.as_view(), name="promote"),
	url(r"^(?i)Testholiday$", views.TestHoliday.as_view(), name="Testholiday"),
	url(r"^(?i)specialoffer$", views.SpecialOffer.as_view(), name="specialoffer"),

	# VN holiday promos
	url(r"^(?i)holidaySpecial-vn$", views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
	url(r"^(?i)day7special-vn$", views.Day7SpecialEN.as_view(), name="day7special-vn"),
	url(r"^(?i)ceospecial-vn$", views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
	url(r"^(?i)fbspecial-vn$", views.FacebookEN.as_view(), name="fbspecial-vn"),
	url(r"^(?i)appspecial-vn$", views.AppSpecialEN.as_view(), name="appspecial-vn"),
	url(r"^(?i)emailspecial-vn$", views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
	url(r"^(?i)vipdeal-vn$", RedirectView.as_view(pattern_name='ceospecial-vn', permanent=True)),
	url(r"^(?i)epower$", views.EPower.as_view(), name="epower"),

	# Old links (redirected)
	url(r"^(?i)vipdeal$", RedirectView.as_view(pattern_name='ceospecial-en', permanent=True)),
	url(r"^(?i)specialdeal$", RedirectView.as_view(pattern_name='appspecial-en', permanent=True)),
	url(r"^(?i)falldeal$", RedirectView.as_view(pattern_name='emailspecial-en', permanent=True)),
	url(r"^(?i)holidaySpecial-en$", views.HolidaySpecial.as_view(), name="holidaySpecial-vn"),
	url(r"^(?i)day7special-en$", views.Day7SpecialEN.as_view(), name="day7special-vn"),
	url(r"^(?i)ceospecial-en$", views.CEOSpecialEN.as_view(), name="ceospecial-vn"),
	url(r"^(?i)fbspecial-en$", views.FacebookEN.as_view(), name="fbspecial-vn"),
	url(r"^(?i)appspecial-en$", views.AppSpecialEN.as_view(), name="appspecial-vn"),
	url(r"^(?i)emailspecial-en$", views.EmailSpecialEN.as_view(), name="emailspecial-vn"),
	# url(r"^(?i)fbspecial-en$", RedirectView.as_view(pattern_name='fbspecial', permanent=True)),
	# url(r"^(?i)ceospecial-en$", RedirectView.as_view(pattern_name='ceospecial', permanent=True)),
	# url(r"^(?i)emailspecial-en$", RedirectView.as_view(pattern_name='emailspecial', permanent=True)),
	# url(r"^(?i)appspecial-en$", RedirectView.as_view(pattern_name='appspecial', permanent=True)),
	# url(r"^(?i)day7special-en$", RedirectView.as_view(pattern_name='day7special-en', permanent=True)),
	# url(r"^(?i)welcomespecial-en$", RedirectView.as_view(pattern_name='welcomespecial-en', permanent=True)),
	# url(r"^(?i)fbspecial-vn$", RedirectView.as_view(pattern_name='fbspecial', permanent=True)),
	# url(r"^(?i)ceospecial-vn$", RedirectView.as_view(pattern_name='ceospecial', permanent=True)),
	# url(r"^(?i)emailspecial-vn$", RedirectView.as_view(pattern_name='emailspecial', permanent=True)),
	# url(r"^(?i)appspecial-vn$", RedirectView.as_view(pattern_name='appspecial', permanent=True)),
	# url(r"^(?i)day7special-vn$", RedirectView.as_view(pattern_name='day7special-en', permanent=True)),
	# url(r"^(?i)welcomespecial-vn$", RedirectView.as_view(pattern_name='welcomespecial-en', permanent=True)),
	# url(r"^(?i)holidaySpecial-vn$", RedirectView.as_view(pattern_name='holidaySpecial', permanent=True)),

	# google verification
	url(r"^googlec7e62fe3a5ce64c9.html$", views.GoogleSearch.as_view(), name="googlec7e62fe3a5ce64c9"),
	url(r"^googlec54ae7914c848522$", views.GoogleVerify.as_view(), name="googlec54ae7914c848522"),


	# url(r"^staging$", views.StagingView.as_view(), name="staging"),
]
