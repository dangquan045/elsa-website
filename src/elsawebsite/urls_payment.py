from django.conf.urls import url
from django.contrib.auth.decorators import login_required

from api import views_fundiin
from elsawebsite import crm_views, landing_views_vn
from elsawebsite.payment import stripe_payment, local_payment, paypal_payment, vietnam_payment, voucher_discount_api
from elsawebsite import landing_views

urlpatterns = [
    # other country payment
    url(r"^get-mojo-url$", local_payment.MojoUrl.as_view(), name="get-mojo-url"),
    url(r"^get-xendit-url$", local_payment.XenditUrl.as_view(), name="get-xendit-url"),
    url(r"^notify_mojo$", local_payment.MojoNotify.as_view(), name="notify_mojo_post"),
    url(r"^notify_xendit$", local_payment.XenditNotify.as_view(), name="notify_xendit_post"),
    url(r"^new-payment/thank-you/mojo", local_payment.MojoReturn.as_view(), name="return_mojo_get"),
    url(r"^new-payment/thank-you/xendit", local_payment.XenditNotify.as_view(), name="return_xendit_get"),

    # Stripe
    url(r"^get-stripe-sub_order$", stripe_payment.StripeSubOrder.as_view(), name="get-stripe-sub_order"),
    url(r"^check-discount-stripe-onetime", stripe_payment.StripeOnetimeOrder.as_view(), name="check-discount-stripe"),
    url(r"^notify_stripe_subscription$", stripe_payment.StripeSubNotify.as_view(), name="notify_stripe_sub_post"),
    url(r"^thank-you/sub_stripe", stripe_payment.StripeSubNotify.as_view(), name="notify_stripe_sub_get"),
    url(r"^thank-you/stripe", stripe_payment.StripeNotify.as_view(), name="return_stripe_get"),
    url(r"^notify_stripe$", stripe_payment.StripeNotify.as_view(), name="notify_stripe_post"),
    url(r"^stripe/checkout$", stripe_payment.StripeCheckout.as_view(), name="stripe_checkout"),
    url(r"^stripe/check-lead-source", stripe_payment.AjaxCheckLeadByOrder.as_view(), name="stripe_check_lead_source"),

    # Vietnam endpoints for payment process: check payment and send voucher
    url(r"^shopee-fix$", login_required(vietnam_payment.ShopeeFix.as_view()), name="shopee-fix"),
    url(r"^get-momo-url$", vietnam_payment.MomoUrl.as_view(), name="get-momo-url"),
    url(r"^get-payoo-form$", vietnam_payment.PayooForm.as_view(), name="get-payoo-form"),
    url(r"^new-payment/thank-you/momo", vietnam_payment.MomoReturn.as_view(), name="return_momo_get"),
    url(r"^new-payment/thank-you/postpaid-momo$", vietnam_payment.MomoPostPaidNotify.as_view(), name="notify_postpaid_momo_get"),
    url(r"^new-payment/thank-you/payoo", vietnam_payment.PayooNotify.as_view(), name="payoo_get"),
    url(r"^new-payment/thank-you/fundiin", vietnam_payment.Fundiin.as_view(), name="fundiin_get"),
    url(r"^thank-you/shopee", vietnam_payment.ShopeeNotify.as_view(), name="shopee_get"),
    url(r"^thank-you/vnpay", vietnam_payment.VNPayReturn.as_view(), name="vnpay_get"),
    url(r"^thank-you/vietnam-paypal", vietnam_payment.PaypalVietnamReturn.as_view(), name="paypal-vietnam"),
    url(r"^thank-you/2c2p-vn", vietnam_payment.My2C2PReturn.as_view(), name="2c2p-vietnam"),
    url(r"^thank-you/2c2p-indo", vietnam_payment.My2C2PReturnID.as_view(), name="2c2p-indo"),
    url(r"^notify_payoo$", vietnam_payment.PayooNotify.as_view(), name="notify_payoo_post"),
    url(r"^notify_momo$", vietnam_payment.MomoReturn.as_view(), name="notify_momo_post"),
    url(r"^notify_postpaid_momo$", vietnam_payment.MomoPostPaidNotify.as_view(), name="notify_postpaid_momo_post"),
    url(r"^notify_shopee$", vietnam_payment.ShopeeNotify.as_view(), name="notify_shopee_post"),
    url(r"^notify_vnpay$", vietnam_payment.VNPayNotify.as_view(), name="notify_vnpay_get"),
    url(r"^notify_paypal_thailand$", vietnam_payment.PaypalVietnamReturn.as_view(), name="notify_paypal_post"),
    url(r"^notify_paypal_taiwan$", vietnam_payment.PaypalTaiwanReturn.as_view(), name="notify_paypal_tw_post"),
    url(r"^notify_paypal_br$", vietnam_payment.PaypalBrazilReturn.as_view(), name="notify_paypal_br_post"),
    url(r"^notify_pagseguro$", vietnam_payment.PagSeguroReturn.as_view(), name="notify_pagseguro_post"),
    url(r"^notify_paypal_indo$", vietnam_payment.PaypalIndoReturn.as_view(), name="notify_paypal_indo_post"),
    url(r"^notify_paypal_ph$", vietnam_payment.PaypalPhilippinesReturn.as_view(), name="notify_paypal_ph_post"),
    url(r"^notify_paypal_sg$", vietnam_payment.PaypalSingaporeReturn.as_view(), name="notify_paypal_sg_post"),
    url(r"^notify_paypal_my$", vietnam_payment.PaypalMalaysiaReturn.as_view(), name="notify_paypal_my_post"),
    url(r"^notify_paypal_jp$", vietnam_payment.PaypalJapanReturn.as_view(), name="notify_paypal_jp_post"),
    url(r"^notify_paypal_hk$", vietnam_payment.PaypalHongkongReturn.as_view(), name="notify_paypal_la_post"),
    url(r"^notify_2c2p_vietnam$", vietnam_payment.My2C2PNotify.as_view(), name="notify_2c2p_post"),
    url(r"^notify_2c2p_indo$", vietnam_payment.My2C2PNotifyID.as_view(), name="notify_2c2p_id_post"),
    url(r"^notify_aftee_taiwan$", vietnam_payment.AfteeTaiwanReturn.as_view(), name="notify_aftee_taiwan_post"),

    # paypal
    url(r"^notify_paypal$", paypal_payment.PaypalNotify.as_view(), name="notify_paypal_post"),
    url(r"^paypal1$", paypal_payment.PayPal.as_view(), name="paypal1"),
    url(r"^thank-you/paypal-tw", vietnam_payment.PaypalTaiwanReturn.as_view(), name="paypal_tw_get"),
    url(r"^thank-you/paypal-br", vietnam_payment.PaypalBrazilReturn.as_view(), name="paypal_br_get"),
    url(r"^thank-you/pagseguro", vietnam_payment.PagSeguroReturn.as_view(), name="pagseguro_get"),
    url(r"^thank-you/paypal-indo", vietnam_payment.PaypalIndoReturn.as_view(), name="paypal_indo_get"),
    url(r"^thank-you/paypal-ph", vietnam_payment.PaypalPhilippinesReturn.as_view(), name="paypal_ph_get"),
    url(r"^thank-you/paypal-sg", vietnam_payment.PaypalSingaporeReturn.as_view(), name="paypal_sg_get"),
    url(r"^thank-you/paypal-my", vietnam_payment.PaypalMalaysiaReturn.as_view(), name="paypal_my_get"),
    url(r"^thank-you/paypal-jp", vietnam_payment.PaypalJapanReturn.as_view(), name="paypal_jp_get"),
    url(r"^thank-you/paypal-hk", vietnam_payment.PaypalHongkongReturn.as_view(), name="paypal_hk_get"),
    url(r"^new-payment/thank-you/paypal", paypal_payment.PayPal.as_view(), name="paypal1"),
    url(r"^thank-you/aftee-tw", vietnam_payment.AfteeTaiwanReturn.as_view(), name="aftee-tw-get"),

    # Fundiin
    url(r"^fundiin/update_tags$", views_fundiin.UpdateTag.as_view(), name="fundiin_update_tags"),
    url(r"^fundiin/update_payment$", views_fundiin.UpdateOrder.as_view(), name="fundiin_update_payment"),
    url(r"^fundiin/order_detail", views_fundiin.OrderDetail.as_view(), name="fundiin_order_detail"),

    # ----- Landing page and payment page in one place using Ajax api to save lead (like promotion pages)
    url(r"^quantity-all", landing_views_vn.QuantityPaymentAllPackages.as_view(), name="quantity-payment-all"),
    url(r"^quantity-payment", landing_views_vn.QuantityPayment.as_view(), name="quantity-payment"),
    url(r"^shopping_cart", landing_views_vn.ShoppingCart.as_view(), name="shopping_cart"),
    url(r"^csr", landing_views_vn.CSR.as_view(), name="csr"),
    url(r"^elsa-csr", landing_views_vn.CSR2.as_view(), name="elsa-csr"),

    # --------------------
    #     lead views     #
    # --------------------
    url(r"^payment$", crm_views.PaymentCOD.as_view(), name="payment"),  # (only) api (GET) save COD info (leadsForm)
    url(r"^chatbot", crm_views.ChatBotView.as_view(), name="chatbot"),
    url(r"^manychat", crm_views.ChatbotManyChat.as_view(), name="manychat"),

    # ----- Landing-page's submit form action: check/save lead into crm & database and render payment page
    url(r"^new-payment$", crm_views.NewPayment.as_view(), name="new-payment"),
    url(r"^new-payment-sendo$", crm_views.NewPaymentSendo.as_view(), name="new-payment-sendo"),
    url(r"^new-payment-vn-aff$", crm_views.NewPaymentVNAffiliate.as_view(), name="new-payment-vn-affiliate"),
    url(r"^new-payment-subscription", crm_views.NewPaymentSubscription.as_view(), name="new-payment-subscription"),
    url(r"^new-payment-discount$", crm_views.NewPaymentDiscount.as_view(), name="new-payment-discount"),
    # just no paypal and cod
    url(r"^payment-noncod$", crm_views.PaymentNonCOD.as_view(), name="new-payment-noncod"),

    url(r"^payment-lead/(.*)$", crm_views.PaymentLead.as_view(), name="payment-lead"),
    url(r"^payment-deal/(.*)$", crm_views.PaymentDeal.as_view(), name="payment-deal"),
    url(r"^exchange_crm_id$", crm_views.ExchangeCrm.as_view(), name="exchange_crm_id"),

    # ----- Ajax api to check and save lead into crm & database
    url(r"^ajax-vat", crm_views.AjaxVat.as_view(), name="ajax-vat"),
    url(r"^ajax-payment", crm_views.AjaxPayment.as_view(), name="ajax-payment"),
    url(r"^ajax-global-lead", crm_views.AjaxGlobalLead.as_view(), name="ajax-global-lead"),
    url(r"^ajax-id-lead", crm_views.AjaxIdLead.as_view(), name="ajax-id-lead"),
    url(r"^ajax-check-lead", crm_views.AjaxCheckLead.as_view(), name="ajax-check-lead"),
    url(r"^check-payment", crm_views.CheckPayment.as_view(), name="check-payment"),
    url(r"^validate-payment", crm_views.ValidatePayment.as_view(), name="validate-payment"),

    # ----- Api for discount
    url(r"^check-discount$", voucher_discount_api.DiscountAPI.as_view(), name="check-discount"),
    url(r"^check-discount-multi$", voucher_discount_api.DiscountMultiAPI.as_view(), name="check-discount-multi"),
    url(r"^check-discount-paypal-vietnam$", voucher_discount_api.DiscountAPIPaypalThailand.as_view(),
        name="check-discount-paypal-vietnam"),
    url(r"^check-paypal-thailand-paynow$", voucher_discount_api.DiscountAPIPaypalThailandOrder.as_view(), name="check-discount-paypal-thailand"),
    url(r"^check-discount-paypal-taiwan$", voucher_discount_api.DiscountAPIPaypalTaiwan.as_view(), name="check-discount-paypal-taiwan"),
    url(r"^check-paypal-taiwan-paynow$", voucher_discount_api.DiscountAPIPaypalTaiwanOrder.as_view(), name="check-discount-paypal-taiwan-order"),
    url(r"^check-discount-aftee-taiwan$", voucher_discount_api.DiscountAPIAFTEE.as_view(), name="check-discount-aftee-taiwan"),
    url(r"^check-discount-paypal-br$", voucher_discount_api.DiscountAPIPaypalBrazil.as_view(), name="check-discount-paypal-br"),
    url(r"^check-paypal-br-paynow$", voucher_discount_api.DiscountAPIPaypalBrazilOrder.as_view(), name="check-discount-paypal-br-order"),
    url(r"^check-discount-paypal-indo$", voucher_discount_api.DiscountAPIPaypalIndo.as_view(), name="check-discount-paypal-indo"),
    url(r"^check-paypal-indo-paynow$", voucher_discount_api.DiscountAPIPaypalIndoOrder.as_view(), name="check-discount-paypal-indo-order"),
    url(r"^check-discount-paypal-sea$", voucher_discount_api.DiscountAPIPaypalSea.as_view(), name="check-discount-paypal-sea"),
    url(r"^check-paypal-sea-paynow$", voucher_discount_api.DiscountAPIPaypalSeaOrder.as_view(), name="check-discount-paypal-sea-order"),
    url(r"^check-discount-paypal-hongkong$", voucher_discount_api.DiscountAPIPaypalHongkong.as_view(), name="check-discount-paypal-hongkong"),
    url(r"^check-paypal-hongkong-paynow$", voucher_discount_api.DiscountAPIPaypalHongkongOrder.as_view(), name="check-discount-paypal-hongkong-order"),
    url(r"^check-discount-paypal-japan$", voucher_discount_api.DiscountAPIPaypalJapan.as_view(), name="check-discount-paypal-japan"),
    url(r"^check-paypal-japan-paynow$", voucher_discount_api.DiscountAPIPaypalJapanOrder.as_view(), name="check-discount-paypal-japan-order"),
    url(r"^check-discount-2c2p-vietnam$", voucher_discount_api.DiscountAPI2C2PVietnam.as_view(),
        name="check-discount-2c2p-vietnam"),
    url(r"^check-discount-2c2p-indo$", voucher_discount_api.DiscountAPI2C2PIndo.as_view(),
        name="check-discount-2c2p-indo"),
    url(r"^check-discount-vnpay$", voucher_discount_api.DiscountVNPay.as_view(),
        name="check-discount-vnpay"),
    url(r"^check-discount-postpaid-momo$", voucher_discount_api.DiscountMomoPostPaid.as_view(),
        name="check-discount-postpaid-momo"),
    url(r"^check-discount-paypal$", voucher_discount_api.DiscountAPIPaypal.as_view(), name="check-discount-paypal"),
    url(r"^check-discount-mojo$", voucher_discount_api.DiscountAPIMojo.as_view(), name="check-discount-mojo"),
    url(r"^check-discount-xendit$", voucher_discount_api.DiscountAPIXendit.as_view(), name="check-discount-xendit"),
    url(r"^check-discount-qr$", voucher_discount_api.DiscountPayooQRCode.as_view(), name="check-discount-qr"),
    url(r"^check-discount-fundiin$", voucher_discount_api.DiscountAPIFundiin.as_view(), name="check-discount-fundiin"),
    url(r"^get-momo-url-discount$", voucher_discount_api.MomoUrlDiscount.as_view(), name="get-momo-url-discount"),
    url(r"^get-payoo-form-discount", voucher_discount_api.PayooFormDiscount.as_view(), name="get-payoo-form-discount"),
    url(r"^get-payoo-discount", voucher_discount_api.PayooFormDiscount.as_view(), name="get-payoo-discount"),
    url(r"^get-qr-code", voucher_discount_api.PayooQRCode.as_view(), name="get-payoo-qr"),
    url(r"^get-shopee-qr-code", voucher_discount_api.ShopeeQRCode.as_view(), name="get-shopee-qr"),
    url(r"^get-shopee-code", voucher_discount_api.ShopeeCode.as_view(), name="get-shopee"),
    url(r"^chatbot-payment$", voucher_discount_api.ChatbotPayment.as_view(), name="chatbot-momo"),
    url(r"^chatbot-payment-payoo$", voucher_discount_api.ChatbotPaymentPayoo.as_view(), name="chatbot-payoo"),
    url(r"^chatbot-payment-cod$", voucher_discount_api.ChatbotPaymentCOD.as_view(), name="chatbot-cod"),
]
