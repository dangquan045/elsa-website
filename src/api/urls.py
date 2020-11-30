from django.conf.urls import url, include
from django.contrib.auth.decorators import login_required

from api import views, youth_union, assessment_test

urlpatterns = [
	url(r"^health-check", views.HealthChecker.as_view(), name="health-check"),
	url(r"^getcode", views.FPTGetCode.as_view(), name="fptgetcode"),
	url(r"^sms-hook", views.SMSFreeCode.as_view(), name="smscode"),
	url(r"^webhook-zoho", views.WebhookZoho.as_view(), name="webhook-zoho"),
	url(r"^lead-to-deal", views.LeadToDealView.as_view(), name="lead-to-deal"),
	url(r"^cod_stage_change_event", views.ZohoCODStageChange.as_view(), name="cod_stage_change_event"),
	url(r"^elsab2bsolution$", views.LandingPageB2BView.as_view(), name="elsab2bsolution"),
	url(r"^integration-chatbot", views.IntegrationChatBotView.as_view(), name="integration-chatbot"),
	url(r"^locations/provinces", views.LocationProvinceView.as_view(), name="location-provinces"),
	url(r"^locations/district", views.LocationDistrictView.as_view(), name="location-district"),
	url(r"^locations/wards", views.LocationWardView.as_view(), name="location-ward"),
	url(r"^voucher-free$", login_required(views.ModelFreeVoucherView.as_view()), name="list-voucher-free"),
	url(r"^voucher-free-null$", login_required(views.ModelFreeVoucherNullView.as_view()), name="list-voucher-free-null"),
	url(r"^voucher-free-th$", views.ModelFreeVoucherThView.as_view(), name="list-voucher-free-th"),
	url(r"^voucher-free-null-th$", views.ModelFreeVoucherNullThView.as_view(), name="list-voucher-free-null-th"),
	url(r"^voucher-free-ja$", login_required(views.ModelFreeVoucherJaView.as_view()), name="list-voucher-free-ja"),
	url(r"^voucher-free-null-ja$", login_required(views.ModelFreeVoucherNullJaView.as_view()), name="list-voucher-free-null-ja"),
	url(r"^voucher-free-all$", login_required(views.ModelFreeVoucherAllView.as_view()), name="list-voucher-free-all"),
	url(r"^cron-gsheet$", views.GheetCron.as_view(), name="cron-gheet"),
	url(r"^cron-unique-discount-code$", views.ClearUsingCron.as_view(), name="clear-using-flag"),
	url(r"^cron-unique-discount-code-cod$", views.ClearUsingCronCOD.as_view(), name="clear-using-flag"),
	url(r"^download-ratio$", views.DownloadFileRatio.as_view(), name="download-ratio"),
	url(r"^download-price$", views.DownloadFilePrice.as_view(), name="download-price"),
	url(r"^check-price$", views.GetPrice.as_view(), name="check-price"),
	url(r"^register-union$", youth_union.YouthRegistrationApi.as_view(), name="union-register"),
	url(r"^register-union-facebook$", youth_union.YouthFacebookApi.as_view(), name="union-register-facebook"),
	url(r"^login-union$", youth_union.YouthLoginApi.as_view(), name="union-login"),
	url(r"^union-stat$", youth_union.YouthUnionDashboard.as_view(), name="union-stat"),
	url(r"^union/province", youth_union.UnionProvinceView.as_view(), name="union-provinces"),
	url(r"^union/district", youth_union.UnionDistrictView.as_view(), name="union-district"),
	url(r"^union/school", youth_union.UnionSchoolView.as_view(), name="union-school"),
	url(r"^union/university", youth_union.UnionUniversityView.as_view(), name="union-university"),
	url(r"^assessment/action", assessment_test.SaveAction.as_view(), name="assessment-test-action"),
	url(r"^free_phone$", views.PhoneVerification.as_view(), name="free_phone"),
	url(r"^vip-waiting$", views.VipWaittingList.as_view(), name="vip-waiting"),
	url(r"^free_phone_voucher", login_required(views.PhoneFreeVoucherView.as_view()), name="free_phone_voucher"),
]

