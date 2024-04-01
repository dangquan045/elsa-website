import json

from django.conf.urls import url, include
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.views import View
from ratelimit.decorators import ratelimit

from api import views, views_internal, views_fundiin, views_cron, views_campaign, views_report, \
    views_b2b_payment, views_account, \
    views_proxy, views_payment_integration, views_payment_check, views_crm, monitoring
from api.views_assets import HMACJS, HMACJSCreator, HMACJSV2
from api.views_test import aff_test
from logs.context import create_log_context_decorator_for_class
from logs.logger import ELSALog
from logs.message import build_message


def trigger_error(request):
    try:
        division_by_zero = 1 / 0
    except:
        ELSALog().critical('trigger_error')


@create_log_context_decorator_for_class(scope='api', logger=__name__, slack_channel='server')
class Error(View):
    def get(self, request):
        self.set_user({'email': 'hung.vu@elsanow.io', 'id': 'hung.vu', 'username': 'hung vu'})
        try:
            division_by_zero = 1 / 0
        except:
            extra_info = {
                'anything': 'useful'
            }
            msg = build_message(function_name='division_by_zero', step_purpose='test exception',
                                message='it may be a typo error')
            ELSALog().critical(msg, extra=extra_info, slack=True, db=False)


# class TestAjax(View):
#     def post(self, request):
#         return HttpResponse(json.dumps({'msg': 'blocked'}), content_type='application/json', status=403)


urlpatterns = [
    # url('sentry-debug/', trigger_error),
    url('sentry-debug/', Error.as_view(), name="error"),
    url('^hmacapi.js', HMACJS.as_view(), name="hmacapi"),
    url('^hmaccreatorapi.js', HMACJSCreator.as_view(), name="hmaccreatorapi"),
    url('^affwefaascs.js', HMACJSV2.as_view(), name="hmacapiv2"),

    # url('aff-test', aff_test),
    # url('ajax-handler/', TestAjax.as_view(), name="TestAjax"),
    # ---- Availability
    url('cron/available', monitoring.AvailableAPI.as_view(), name="available"),
    # -------------------------------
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
    url(r"^rerun/botcake-momo$", login_required(views_payment_check.RerunBotcakeMomo.as_view()), name="check-botcache"),
    url(r"^rerun/2c2p-indo$", login_required(views_payment_check.Rerun2c2pIndo.as_view()), name="re-run-2c2p-indo"),
    url(r"^check-momo$", login_required(views_payment_check.CheckMomo.as_view()), name="check-momo"),
    # url(r"^check-payoo$", login_required(views.CheckMomo.as_view()), name="check-payoo"),
    # url(r"^check-shopee$", login_required(views.CheckMomo.as_view()), name="check-shopee"),
    url(r"^rerun/affiliate_tracking$", views_cron.AffiliateRerunFailCase.as_view(), name="affiliate-tracking$"),
    url(r"^cron/cron-gsheet$", views_cron.GheetCron.as_view(), name="cron-gheet"),
    url(r"^cron/debug-cron-gsheet$", views_cron.GheetCronDebug.as_view(), name="cron-gheet-debug"),
    url(r"^cron/clean$", views_cron.CleanCron.as_view(), name="cron-clear"),
    url(r"^cron/paypal$", views_cron.PaypalCron.as_view(), name="cron-paypal"),
    url(r"^cron/mojo", views_cron.MojoCron.as_view(), name="cron-mojo"),
    url(r"^cron/cron-gotit-using$", views_cron.ClearUsingGotitVoucherCron.as_view(), name="clear-using-gotit"),
    url(r"^cron/cron-gotit-used$", views_cron.ClearUsedGotitVoucherCron.as_view(), name="clear-used-gotit"),
    url(r"^cron/cron-unique-discount-code$", views_cron.ClearUsingCron.as_view(), name="clear-using-flag"),
    url(r"^cron/cron-unique-discount-code-cod$", views_cron.ClearUsingCronCOD.as_view(), name="clear-using-flag"),
    url(r"^cron/download-ratio$", views_cron.DownloadFileRatio.as_view(), name="download-ratio"),
    url(r"^cron/hubspot-lead$", views_cron.HubSpotLeadCron.as_view(), name="hubspot-lead"),
    url(r"^cron/hubspot-deal$", views_cron.HubSpotDealCron.as_view(), name="hubspot-deal"),
    url(r"^cron/clear-crm-lead$", views_cron.ClearCRMLead.as_view(), name="clear-crm-lead"),
    url(r"^cron/clear-crm-lead-fake$", views_cron.ClearCRMLeadFake.as_view(), name="clear-crm-lead-fake"),
    url(r"^cron/cpql$", views_cron.AccessTradeCPQLCron.as_view(), name="accesstrade-cpql"),
    url(r"^cron/insert-crm-lead-fake$", views_cron.CRMInsertLeadFake.as_view(), name="insert-crm-lead-fake"),
    url(r"^cron/yola-voucher-count$", views_cron.YolaVoucherCron.as_view(), name="yola-voucher-count"),
    url(r"^download-price$", views.DownloadFilePrice.as_view(), name="download-price"),
    url(r"^check-price$", login_required(views.GetPrice.as_view()), name="check-price"),
    url(r"^check-ratio$", login_required(views.GetRatio.as_view()), name="check-ratio"),
    url(r"^turn-captcha", login_required(views.TurnCaptchaOnOff.as_view()), name="turn-catpcha"),
    url(r"^clear-cache", login_required(views.ClearCache.as_view()), name="clear-cache"),
    url(r"^get-price-by-code$", views.GetPriceByCode.as_view(), name="get-price-by-code"),
    url(r"^get-price-by-2ndcode$", views.GetPriceBySecondCode.as_view(), name="get-price-by-2ndcode"),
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
    url(r"^report/gsheet$", views_report.GsheetFailCases.as_view(), name="gsheet-report"),
    url(r"^fundiin-order", login_required(views_fundiin.FundiinOrderView.as_view()), name="fundiin-view"),
    url(r"^free_phone$", views.PhoneVerification.as_view(), name="free_phone"),
    url(r"^free-phone-external-voucher$", views.PhoneVerificationExternalVoucher.as_view(), name="free_phone_external_voucher"),
    # campaign
    url(r"^vip-waiting$", views_campaign.VipWaittingList.as_view(), name="vip-waiting"),
    url(r"^vip-waiting-email$", views_campaign.VipWaittingEmail.as_view(), name="vip-waiting-email"),
    url(r"^vip-waiting-email-tmp$", views_campaign.VipWaittingEmailTmp.as_view(), name="vip-waiting-email-tmp"),
    url(r"^campaign/registration$", views_campaign.registerCampaign.as_view(), name="campaign-registration"),
    url(r"^campaign/bonus-entry$", views_campaign.BonusEntry.as_view(), name="campaign-bonus-entry"),
    url(r"^campaign/referral-count$", views_campaign.ReferralCount.as_view(), name="campaign-referral-count"),
    url(r"^campaign/invite-friend-email$", views_campaign.EmailInviteFriend.as_view(), name="invite-friend-email"),
    url(r"^campaign/invite-friend-tmp$", views_campaign.EmailInviteFriendTmp.as_view(), name="invite-friend-tmp"),
    url(r"^signup$", views_account.SignUp.as_view(), name="api-signup"),
    url(r"^login$", views_account.LoginView.as_view(), name="api-login"),
    url(r"^profile", views_account.ProfileView.as_view(), name="api-profile"),
    # url(r"^vietcetera-token", views.FPTGetCode.as_view(), name="vietcetera-token"),
    url(r"^partner/registry$", views.PartnerRegistry.as_view(), name="partner-registry"),
    url(r"^partner/registry-new$", views.PartnerRegistryNew.as_view(), name="partner-registry-new"),
    url(r"^shopee-payment-status$", views.ShopeePayStatus.as_view(), name="shopeepay-status"),
    url(r"^proxy/pronounce", views_proxy.SpeechAPI.as_view(), name="proxy-pronounce"),
    url(r"^proxy/ai", views_proxy.ELSAAIAPI.as_view(), name="proxy-ai"),
    url(r"^checkin/ai", views_proxy.ELSAAIAPICHECKIN.as_view(), name="checkin-ai"),
    url(r"^contact/submit$", views.ContactSubmit.as_view(), name="contact-submit"),
    url(r"^request-api-key$", views.RequestAPIKey.as_view(), name="request-api-key"),
    url(r"^botcake-momo$", views_payment_integration.BotCakeMomo.as_view(), name="bot-cake-momo"),
    url(r"^application-form$", views.ApplicationForm.as_view(), name="application-form"),
    url(r"^elsa-config$", views.ElsaGlobalConfig.as_view(), name="elsa-config"),
    url(r"^get-ip$", views.GetIP.as_view(), name="get-ip"),
    url(r"^campaign/k12$", views_campaign.registerCampaignK12.as_view(), name="campaign-registration"),
    url(r"^get-user-by-email$", ratelimit(key='ip', method='POST', rate='5/m', block=True)(views_account.GetUserByEmail.as_view()), name="get-user-by-email"),
    url(r"^get-crm-info$", ratelimit(key='ip', method='POST', rate='5/m', block=True)(views_crm.CrmInfo.as_view()),
        name="get-crm-info"),
    url(r"^crm-reason-v2-change$", views_crm.WebhookZohoCrmReasonV2Change.as_view(), name="crm-reason-v2-change"),
    url(r"^get-combo-by-ids$", views.GetComboByIds.as_view(), name="get-combo-by-ids"),
    url(r"^clear-record-cache$", views.ClearMemCache.as_view(), name="clear-record-cache"),
    url(r"^get-order-info$", views_internal.GetOrderInfo.as_view(), name="get-order-info"),
]
