from django.conf.urls import url, include
from django.contrib.auth.decorators import login_required
from ratelimit.decorators import ratelimit

from api import views, assessment_test, fundiin, cron_views, campaign_views, report_views, b2b_payment, account, \
	proxy_views
from api.test_views import aff_test


def trigger_error(request):
	division_by_zero = 1 / 0


urlpatterns = [
	url('sentry-debug/', trigger_error),
	url('aff-test', aff_test),
	# url(r"^ss/query/(?P<job_id>.*)/$", ai_api.SilentListener.as_view(), name="ss-get"),
	# url(r"^ss/submit$", ai_api.SilentListener.as_view(), name="ss-post"),
	# url(r"^health-check", views.HealthChecker.as_view(), name="health-check"),
	url(r"^getcode", views.FPTGetCode.as_view(), name="fptgetcode"),
	url(r"^sms-hook", views.SMSFreeCode.as_view(), name="smscode"),
	url(r"^webhook-zoho", views.WebhookZoho.as_view(), name="webhook-zoho"),
	# url(r"^lead-to-deal", views.LeadToDealView.as_view(), name="lead-to-deal"),
	url(r"^cod_stage_change_event", views.ZohoCODStageChange.as_view(), name="cod_stage_change_event"),
	url(r"^elsab2bsolution$", ratelimit(key='ip', method='POST', rate='5/m', block=True)(views.LandingPageB2BView.as_view()), name="elsab2bsolution"),
	url(r"^b2b/paypal$", b2b_payment.CheckPaypal.as_view(), name="elsa-b2b-paypal"),
	url(r"^b2b/checkout$", b2b_payment.Paypal.as_view(), name="elsa-b2b-checkout"),
	# url(r"^integration-chatbot", views.IntegrationChatBotView.as_view(), name="integration-chatbot"),
	url(r"^locations/provinces", views.LocationProvinceView.as_view(), name="location-provinces"),
	url(r"^locations/district", views.LocationDistrictView.as_view(), name="location-district"),
	url(r"^locations/wards", views.LocationWardView.as_view(), name="location-ward"),
	url(r"^check-paypal$", login_required(views.CheckPaypal.as_view()), name="check-paypal"),
	# url(r"^check-momo$", login_required(views.CheckMomo.as_view()), name="check-momo"),
	url(r"^rerun/affiliate_tracking$", cron_views.AffiliateRerunFailCase.as_view(), name="affiliate-tracking$"),
	url(r"^cron/cron-gsheet$", cron_views.GheetCron.as_view(), name="cron-gheet"),
	url(r"^cron/clean$", cron_views.CleanCron.as_view(), name="cron-clear"),
	url(r"^cron/paypal$", cron_views.PaypalCron.as_view(), name="cron-paypal"),
	url(r"^cron/mojo", cron_views.MojoCron.as_view(), name="cron-mojo"),
	url(r"^cron/cron-gotit-using$", cron_views.ClearUsingGotitVoucherCron.as_view(), name="clear-using-gotit"),
	url(r"^cron/cron-gotit-used$", cron_views.ClearUsedGotitVoucherCron.as_view(), name="clear-used-gotit"),
	url(r"^cron/cron-unique-discount-code$", cron_views.ClearUsingCron.as_view(), name="clear-using-flag"),
	url(r"^cron/cron-unique-discount-code-cod$", cron_views.ClearUsingCronCOD.as_view(), name="clear-using-flag"),
	url(r"^cron/download-ratio$", cron_views.DownloadFileRatio.as_view(), name="download-ratio"),
	url(r"^download-price$", views.DownloadFilePrice.as_view(), name="download-price"),
	url(r"^check-price$", login_required(views.GetPrice.as_view()), name="check-price"),
	url(r"^turn-captcha", login_required(views.TurnCaptchaOnOff.as_view()), name="turn-catpcha"),
	url(r"^clear-cache", login_required(views.ClearCache.as_view()), name="clear-cache"),
	url(r"^get-price-by-code$", views.GetPriceByCode.as_view(), name="get-price-by-code"),
	# url(r"^register-union$", youth_union.YouthRegistrationApi.as_view(), name="union-register"),
	# url(r"^register-union-facebook$", youth_union.YouthFacebookApi.as_view(), name="union-register-facebook"),
	# url(r"^login-union$", youth_union.YouthLoginApi.as_view(), name="union-login"),
	# url(r"^union-stat$", youth_union.YouthUnionDashboard.as_view(), name="union-stat"),
	# url(r"^union/province", youth_union.UnionProvinceView.as_view(), name="union-provinces"),
	# url(r"^union/district", youth_union.UnionDistrictView.as_view(), name="union-district"),
	# url(r"^union/school", youth_union.UnionSchoolView.as_view(), name="union-school"),
	# url(r"^union/university", youth_union.UnionUniversityView.as_view(), name="union-university"),
	# url(r"^assessment/action", assessment_test.SaveAction.as_view(), name="assessment-test-action"),
	url(r"^voucher-free$", login_required(report_views.ModelFreeVoucherView.as_view()), name="list-voucher-free"),
	url(r"^voucher-free-null$", login_required(report_views.ModelFreeVoucherNullView.as_view()), name="list-voucher-free-null"),
	url(r"^voucher-free-th$", login_required(report_views.ModelFreeVoucherThView.as_view()), name="list-voucher-free-th"),
	url(r"^voucher-free-null-th$", login_required(report_views.ModelFreeVoucherNullThView.as_view()), name="list-voucher-free-null-th"),
	url(r"^voucher-free-ja$", login_required(report_views.ModelFreeVoucherJaView.as_view()), name="list-voucher-free-ja"),
	url(r"^voucher-free-null-ja$", login_required(report_views.ModelFreeVoucherNullJaView.as_view()), name="list-voucher-free-null-ja"),
	url(r"^voucher-free-all$", login_required(report_views.ModelFreeVoucherAllView.as_view()), name="list-voucher-free-all"),
	url(r"^free_phone_voucher", login_required(report_views.PhoneFreeVoucherView.as_view()), name="free_phone_voucher"),
	url(r"^fundiin-order", login_required(fundiin.FundiinOrderView.as_view()), name="fundiin-view"),
	url(r"^free_phone$", views.PhoneVerification.as_view(), name="free_phone"),
	# campaign
	url(r"^vip-waiting$", campaign_views.VipWaittingList.as_view(), name="vip-waiting"),
	url(r"^vip-waiting-email$", campaign_views.VipWaittingEmail.as_view(), name="vip-waiting-email"),
	url(r"^vip-waiting-email-tmp$", campaign_views.VipWaittingEmailTmp.as_view(), name="vip-waiting-email-tmp"),
	url(r"^campaign/registration$", campaign_views.registerCampaign.as_view(), name="campaign-registration"),
	url(r"^campaign/bonus-entry$", campaign_views.BonusEntry.as_view(), name="campaign-bonus-entry"),
	url(r"^campaign/referral-count$", campaign_views.ReferralCount.as_view(), name="campaign-referral-count"),
	url(r"^campaign/invite-friend-email$", campaign_views.EmailInviteFriend.as_view(), name="invite-friend-email"),
	url(r"^campaign/invite-friend-tmp$", campaign_views.EmailInviteFriendTmp.as_view(), name="invite-friend-tmp"),
	url(r"^signup", account.SignUp.as_view(), name="signup"),
	url(r"^login", account.LoginView.as_view(), name="login"),
	# url(r"^vietcetera-token", views.FPTGetCode.as_view(), name="vietcetera-token"),
	url(r"^partner/registry$", views.PartnerRegistry.as_view(), name="partner-registry"),
	url(r"^shopee-payment-status$", views.ShopeePayStatus.as_view(), name="shopeepay-status"),
	url(r"^proxy/pronounce", proxy_views.SpeechAPI.as_view(), name="proxy-pronounce"),
	url(r"^contact/submit$", views.ContactSubmit.as_view(), name="contact-submit"),
	url(r"^request-api-key$", views.RequestAPIKey.as_view(), name="contact-submit"),
]

