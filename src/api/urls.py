from django.conf.urls import url
from django.contrib.auth.decorators import login_required
from ratelimit.decorators import ratelimit
from api import views, views_internal, views_cron, views_campaign, views_report, \
    views_b2b_payment, views_account, views_api_client, \
    views_proxy, views_payment_integration, views_payment_check, views_crm, views_healthcheck, views_redis
from api.views_assets import HMACJS, HMACJSCreator, HMACJSV2
from influencers import views as influencer_views
from helper import views as helper_views


urlpatterns = [
    url('^hmacapi.js', HMACJS.as_view(), name="hmacapi"),
    url('^hmaccreatorapi.js', HMACJSCreator.as_view(), name="hmaccreatorapi"),
    url('^affwefaascs.js', HMACJSV2.as_view(), name="hmacapiv2"),

    # ---- Healthcheck
    url(r"^health$", views_healthcheck.HealthCheckView.as_view(), name="healthcheck"),

    # ---- Availability
    url('^cron/available/server$', views_healthcheck.AvailableAPI.as_view(), name="available-server"),
    url('^cron/available/database$', views_healthcheck.AvailableDatabase.as_view(), name="available-database"),
    url('^cron/available/redis$', views_healthcheck.AvailableRedis.as_view(), name="available-redis"),
    url('^cron/available/sms$', views_healthcheck.AvailableSMS.as_view(), name="available-sms"),
    url('^cron/available/crm$', views_healthcheck.AvailableCRM.as_view(), name="available-crm"),
    url('^cron/available/hubspot$', views_healthcheck.AvailableHubspotAPI.as_view(), name="available-catalog"),
    url('^cron/available/payment-price$', views_healthcheck.AvailablePaymentPriceAPI.as_view(), name="avai-payment-price"),
    url('^cron/available/voucher$', views_healthcheck.AvailableVoucherAPI.as_view(), name="available-voucher"),
    url('^cron/available/influencer$', views_healthcheck.AvailableInfluencerAPI.as_view(), name="available-influencer"),
    url('^cron/available/growth$', views_healthcheck.AvailableGrowthAPI.as_view(), name="available-growth"),
    url('^cron/available/catalog$', views_healthcheck.AvailableCatalogAPI.as_view(), name="available-catalog"),
    # -------------------------------
    # url(r"^ss/query/(?P<job_id>.*)/$", ai_api.SilentListener.as_view(), name="ss-get"),
    # url(r"^ss/submit$", ai_api.SilentListener.as_view(), name="ss-post"),
    # -------------------------------
    url(r"^getcode", views.FPTGetCode.as_view(), name="fptgetcode"),
    url(r"^sms-hook", views.SMSFreeCode.as_view(), name="smscode"),
    url(r"^webhook-zoho", views.WebhookZoho.as_view(), name="webhook-zoho"),
    url(r"^cod_stage_change_event", views.ZohoCODStageChange.as_view(), name="cod_stage_change_event"),
    url(r"^elsab2bsolution$", ratelimit(key='ip', method='POST', rate='10/m', block=True)(views.LandingPageB2BView.as_view()), name="elsab2bsolution"),
    url(r"^hs-add-contact$", ratelimit(key='ip', method='POST', rate='10/m', block=True)(views.HubspotAddNewContact.as_view()), name="hubspot_add_contact"),
    url(r"^b2b/paypal$", views_b2b_payment.CheckPaypal.as_view(), name="elsa-b2b-paypal"),
    url(r"^b2b/checkout$", views_b2b_payment.Paypal.as_view(), name="elsa-b2b-checkout"),
    url(r"^locations/provinces", views.LocationProvinceView.as_view(), name="location-provinces"),
    url(r"^locations/district", views.LocationDistrictView.as_view(), name="location-district"),
    url(r"^locations/wards", views.LocationWardView.as_view(), name="location-ward"),
    url(r"^mass-convert-lead", views.ConvertLeadAPI.as_view(), name="mass-convert-lead"),
    # -------------------------------
    url(r"^check-paypal$", login_required(views_payment_check.CheckPaypal.as_view()), name="check-paypal"),
    url(r"^rerun/2c2p-indo$", login_required(views_payment_check.Rerun2c2pIndo.as_view()), name="re-run-2c2p-indo"),
    url(r"^rerun/2c2p-thailand$", login_required(views_payment_check.Rerun2C2PThailand.as_view()), name="re-run-2c2p-thailand"),
    url(r"^rerun/aftee-taiwan$", views_payment_check.RerunAfteeTaiwan.as_view(), name="re-run-aftee-taiwan"),
    # url(r"^check-payoo$", login_required(views.CheckMomo.as_view()), name="check-payoo"),
    # url(r"^check-shopee$", login_required(views.CheckMomo.as_view()), name="check-shopee"),
    url(r"^botcake-momo$", views_payment_integration.BotCakeMomo.as_view(), name="bot-cake-momo"),
    # -------------------------------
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
    url(r"^cron/convert-lead$", views_cron.ZohoFailedConversionCron.as_view(), name="cron-zoho-convert-lead"),
    url(r"^cron/cpql$", views_cron.AccessTradeCPQLCron.as_view(), name="accesstrade-cpql"),
    url(r"^cron/insert-crm-lead-fake$", views_cron.CRMInsertLeadFake.as_view(), name="insert-crm-lead-fake"),
    url(r"^cron/yola-voucher-count$", views_cron.YolaVoucherCron.as_view(), name="yola-voucher-count"),
    url(r"^cron/clear-payment-fail$", views_cron.ClearPaymentFailCase.as_view(), name="clear_payment_fail"),
    # -------------------------------
    # campaign
    # url(r"^register-union$", youth_union.YouthRegistrationApi.as_view(), name="union-register"),
    # url(r"^register-union-facebook$", youth_union.YouthFacebookApi.as_view(), name="union-register-facebook"),
    # url(r"^login-union$", youth_union.YouthLoginApi.as_view(), name="union-login"),
    # url(r"^union-stat$", youth_union.YouthUnionDashboard.as_view(), name="union-stat"),
    # url(r"^union/province", youth_union.UnionProvinceView.as_view(), name="union-provinces"),
    # url(r"^union/district", youth_union.UnionDistrictView.as_view(), name="union-district"),
    # url(r"^union/school", youth_union.UnionSchoolView.as_view(), name="union-school"),
    # url(r"^union/university", youth_union.UnionUniversityView.as_view(), name="union-university"),
    # -------------------------------
    # campaign
    # url(r"^vip-waiting$", views_campaign.VipWaittingList.as_view(), name="vip-waiting"),
    # url(r"^vip-waiting-email$", views_campaign.VipWaittingEmail.as_view(), name="vip-waiting-email"),
    # url(r"^vip-waiting-email-tmp$", views_campaign.VipWaittingEmailTmp.as_view(), name="vip-waiting-email-tmp"),
    # url(r"^campaign/registration$", views_campaign.registerCampaign.as_view(), name="campaign-registration"),
    # url(r"^campaign/bonus-entry$", views_campaign.BonusEntry.as_view(), name="campaign-bonus-entry"),
    # url(r"^campaign/referral-count$", views_campaign.ReferralCount.as_view(), name="campaign-referral-count"),
    # url(r"^campaign/invite-friend-email$", views_campaign.EmailInviteFriend.as_view(), name="invite-friend-email"),
    # url(r"^campaign/invite-friend-tmp$", views_campaign.EmailInviteFriendTmp.as_view(), name="invite-friend-tmp"),
    # url(r"^campaign/k12$", views_campaign.registerCampaignK12.as_view(), name="campaign-registration"),
    # -------------------------------
    url(r"^voucher-free$", login_required(views_report.ModelFreeVoucherView.as_view()), name="list-voucher-free"),
    url(r"^voucher-free-null$", login_required(views_report.ModelFreeVoucherNullView.as_view()), name="list-voucher-free-null"),
    url(r"^voucher-free-th$", login_required(views_report.ModelFreeVoucherThView.as_view()), name="list-voucher-free-th"),
    url(r"^voucher-free-null-th$", login_required(views_report.ModelFreeVoucherNullThView.as_view()), name="list-voucher-free-null-th"),
    url(r"^voucher-free-ja$", login_required(views_report.ModelFreeVoucherJaView.as_view()), name="list-voucher-free-ja"),
    url(r"^voucher-free-null-ja$", login_required(views_report.ModelFreeVoucherNullJaView.as_view()), name="list-voucher-free-null-ja"),
    url(r"^voucher-free-all$", login_required(views_report.ModelFreeVoucherAllView.as_view()), name="list-voucher-free-all"),
    url(r"^free_phone_voucher", login_required(views_report.PhoneFreeVoucherView.as_view()), name="free_phone_voucher"),
    url(r"^free_phone$", views.PhoneVerification.as_view(), name="free_phone"),
    url(r"^free-phone-external-voucher$", views.PhoneVerificationExternalVoucher.as_view(), name="free_phone_external_voucher"),
    # -------------------------------
    url(r"^signup$", views_account.SignUp.as_view(), name="api-signup"),
    url(r"^login$", views_account.LoginView.as_view(), name="api-login"),
    url(r"^profile", views_account.ProfileView.as_view(), name="api-profile"),

    url(r"^partner/registry$", views.PartnerRegistry.as_view(), name="partner-registry"),
    url(r"^partner/registry-new$", views.PartnerRegistryNew.as_view(), name="partner-registry-new"),
    url(r"^shopee-payment-status$", views.ShopeePayStatus.as_view(), name="shopeepay-status"),
    # -------------------------------
    url(r"^proxy/pronounce", views_proxy.SpeechAPI.as_view(), name="proxy-pronounce"),
    url(r"^proxy/ai", views_proxy.ELSAAIAPI.as_view(), name="proxy-ai"),
    url(r"^checkin/ai", views_proxy.ELSAAIAPICHECKIN.as_view(), name="checkin-ai"),
    # -------------------------------
    url(r"^client/auth$", views_api_client.Auth.as_view(), name="client-auth"),
    url(r"^client/tok$", views_api_client.Authorization.as_view(), name="client-authorize"),
    url(r"^client/heartbeat", views_api_client.Heartbeat.as_view(), name="client-heartbeat"),
    url(r"^client/scenarios", views_api_client.Scenarios.as_view(), name="client-scenarios"),
    url(r"^client/end-conversation", views_api_client.EndConversation.as_view(), name="client-scenarios"),
    # -------------------------------
    url(r"^contact/submit$", views.ContactSubmit.as_view(), name="contact-submit"),
    url(r"^request-api-key$", views.RequestAPIKey.as_view(), name="request-api-key"),
    url(r"^application-form$", views.ApplicationForm.as_view(), name="application-form"),
    # -------------------------------
    url("__bg_queue_status__/", helper_views.bg_queue_status, name="background-queue-status"),
    url(r"^get-redis$", login_required(views_redis.GetRedisValue.as_view()), name="get-redis"),
    url(r"^del-redis$", login_required(views_redis.DelRedisValue.as_view()), name="del-redis"),
    url(r"^check-ratio$", login_required(views.GetRatio.as_view()), name="check-ratio"),
    url(r"^download-price$", views.DownloadFilePrice.as_view(), name="download-price"),
    url(r"^check-price$", login_required(views.GetPrice.as_view()), name="check-price"),
    url(r"^turn-captcha", login_required(views.TurnCaptchaOnOff.as_view()), name="turn-catpcha"),
    url(r"^clear-cache", login_required(views.ClearCache.as_view()), name="clear-cache"),
    url(r"^get-price-by-code$", views.GetPriceByCode.as_view(), name="get-price-by-code"),
    url(r"^get-price-by-2ndcode$", views.GetPriceBySecondCode.as_view(), name="get-price-by-2ndcode"),
    url(r"^elsa-config$", views.ElsaGlobalConfig.as_view(), name="elsa-config"),
    url(r"^get-ip$", views.GetIP.as_view(), name="get-ip"),
    url(r"^get-user-by-email$", ratelimit(key='ip', method='POST', rate='5/m', block=True)(views_account.GetUserByEmail.as_view()), name="get-user-by-email"),
    url(r"^get-crm-info$", ratelimit(key='ip', method='POST', rate='5/m', block=True)(views_crm.CrmInfo.as_view()), name="get-crm-info"),
    url(r"^get-subform-packages$", views_crm.SubformPackages.as_view(), name="get-subform-packages"),
    url(r"^crm-reason-v2-change$", views_crm.WebhookZohoCrmReasonV2Change.as_view(), name="crm-reason-v2-change"),
    url(r"^get-combo-by-ids$", views.GetComboByIds.as_view(), name="get-combo-by-ids"),
    url(r"^clear-record-cache$", views.ClearMemCache.as_view(), name="clear-record-cache"),
    url(r"^get-order-info$", views_internal.GetOrderInfo.as_view(), name="get-order-info"),
    url(r"^ja$", influencer_views.JapanHomePageView.as_view(), name="ja"),
    url(r"^get-ichannels-orders$", views_crm.SearchIchannelsLeads.as_view(), name="get-ichannels-orders"),
]
