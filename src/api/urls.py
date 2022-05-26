from django.conf.urls import url, include
from django.contrib.auth.decorators import login_required
from ratelimit.decorators import ratelimit

from api import views, views_assessment_test, views_fundiin, views_cron, views_campaign, views_report, \
	views_b2b_payment, views_account, \
	views_proxy, views_payment_integration, views_payment_check
from api.views_test import aff_test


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
	url(r"^b2b/paypal$", views_b2b_payment.CheckPaypal.as_view(), name="elsa-b2b-paypal"),
	url(r"^b2b/checkout$", views_b2b_payment.Paypal.as_view(), name="elsa-b2b-checkout"),
	# url(r"^integration-chatbot", views.IntegrationChatBotView.as_view(), name="integration-chatbot"),
	url(r"^locations/provinces", views.LocationProvinceView.as_view(), name="location-provinces"),
	url(r"^locations/district", views.LocationDistrictView.as_view(), name="location-district"),
	url(r"^locations/wards", views.LocationWardView.as_view(), name="location-ward"),
	url(r"^check-paypal$", login_required(views_payment_check.CheckPaypal.as_view()), name="check-paypal"),
	# url(r"^check-momo$", login_required(views.CheckMomo.as_view()), name="check-momo"),
	# url(r"^check-payoo$", login_required(views.CheckMomo.as_view()), name="check-payoo"),
	# url(r"^check-shopee$", login_required(views.CheckMomo.as_view()), name="check-shopee"),
	url(r"^rerun/affiliate_tracking$", views_cron.AffiliateRerunFailCase.as_view(), name="affiliate-tracking$"),
	url(r"^cron/cron-gsheet$", views_cron.GheetCron.as_view(), name="cron-gheet"),
	url(r"^cron/clean$", views_cron.CleanCron.as_view(), name="cron-clear"),
	url(r"^cron/paypal$", views_cron.PaypalCron.as_view(), name="cron-paypal"),
	url(r"^cron/mojo", views_cron.MojoCron.as_view(), name="cron-mojo"),
	url(r"^cron/cron-gotit-using$", views_cron.ClearUsingGotitVoucherCron.as_view(), name="clear-using-gotit"),
	url(r"^cron/cron-gotit-used$", views_cron.ClearUsedGotitVoucherCron.as_view(), name="clear-used-gotit"),
	url(r"^cron/cron-unique-discount-code$", views_cron.ClearUsingCron.as_view(), name="clear-using-flag"),
	url(r"^cron/cron-unique-discount-code-cod$", views_cron.ClearUsingCronCOD.as_view(), name="clear-using-flag"),
	url(r"^cron/download-ratio$", views_cron.DownloadFileRatio.as_view(), name="download-ratio"),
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
	url(r"^voucher-free$", login_required(views_report.ModelFreeVoucherView.as_view()), name="list-voucher-free"),
	url(r"^voucher-free-null$", login_required(views_report.ModelFreeVoucherNullView.as_view()), name="list-voucher-free-null"),
	url(r"^voucher-free-th$", login_required(views_report.ModelFreeVoucherThView.as_view()), name="list-voucher-free-th"),
	url(r"^voucher-free-null-th$", login_required(views_report.ModelFreeVoucherNullThView.as_view()), name="list-voucher-free-null-th"),
	url(r"^voucher-free-ja$", login_required(views_report.ModelFreeVoucherJaView.as_view()), name="list-voucher-free-ja"),
	url(r"^voucher-free-null-ja$", login_required(views_report.ModelFreeVoucherNullJaView.as_view()), name="list-voucher-free-null-ja"),
	url(r"^voucher-free-all$", login_required(views_report.ModelFreeVoucherAllView.as_view()), name="list-voucher-free-all"),
	url(r"^free_phone_voucher", login_required(views_report.PhoneFreeVoucherView.as_view()), name="free_phone_voucher"),
	url(r"^fundiin-order", login_required(views_fundiin.FundiinOrderView.as_view()), name="fundiin-view"),
	url(r"^free_phone$", views.PhoneVerification.as_view(), name="free_phone"),
	# campaign
	url(r"^vip-waiting$", views_campaign.VipWaittingList.as_view(), name="vip-waiting"),
	url(r"^vip-waiting-email$", views_campaign.VipWaittingEmail.as_view(), name="vip-waiting-email"),
	url(r"^vip-waiting-email-tmp$", views_campaign.VipWaittingEmailTmp.as_view(), name="vip-waiting-email-tmp"),
	url(r"^campaign/registration$", views_campaign.registerCampaign.as_view(), name="campaign-registration"),
	url(r"^campaign/bonus-entry$", views_campaign.BonusEntry.as_view(), name="campaign-bonus-entry"),
	url(r"^campaign/referral-count$", views_campaign.ReferralCount.as_view(), name="campaign-referral-count"),
	url(r"^campaign/invite-friend-email$", views_campaign.EmailInviteFriend.as_view(), name="invite-friend-email"),
	url(r"^campaign/invite-friend-tmp$", views_campaign.EmailInviteFriendTmp.as_view(), name="invite-friend-tmp"),
	url(r"^signup", views_account.SignUp.as_view(), name="signup"),
	url(r"^login", views_account.LoginView.as_view(), name="login"),
	url(r"^profile", views_account.ProfileView.as_view(), name="profile"),
	# url(r"^vietcetera-token", views.FPTGetCode.as_view(), name="vietcetera-token"),
	url(r"^partner/registry$", views.PartnerRegistry.as_view(), name="partner-registry"),
	url(r"^shopee-payment-status$", views.ShopeePayStatus.as_view(), name="shopeepay-status"),
	url(r"^proxy/pronounce", views_proxy.SpeechAPI.as_view(), name="proxy-pronounce"),
	url(r"^contact/submit$", views.ContactSubmit.as_view(), name="contact-submit"),
	url(r"^request-api-key$", views.RequestAPIKey.as_view(), name="request-api-key"),
	url(r"^botcake-momo$", views_payment_integration.BotCakeMomo.as_view(), name="bot-cake-momo"),
	url(r"^application-form$", views.ApplicationForm.as_view(), name="application-form"),
	url(r"^elsa-config$", views.ElsaGlobalConfig.as_view(), name="elsa-config"),
	url(r"^campaign/k12$", views_campaign.registerCampaignK12.as_view(), name="campaign-registration"),
]

