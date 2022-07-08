from django.conf.urls import url
from django.contrib.auth.decorators import login_required

from api import views_fundiin
from elsawebsite import payment_views, baseviews
from elsawebsite.payment import stripe_payment
from elsawebsite import lead_views
from elsawebsite import landing_views

urlpatterns = [
    # Endpoint for payment process: check payment and send voucher
    url(r"^momo-fix$", login_required(payment_views.MomoFix.as_view()), name="momo-fix"),
    url(r"^payoo-fix$", login_required(payment_views.PayooFix.as_view()), name="payoo-fix"),
    # url(r"^paypal-fix$", login_required(payment_views.PaypalFix.as_view()), name="payoo-fix"),
    url(r"^get-momo-url$", lead_views.MomoUrl.as_view(), name="get-momo-url"),
    url(r"^get-momo-url-discount$", lead_views.MomoUrlDiscount.as_view(), name="get-momo-url-discount"),
    url(r"^get-mojo-url$", lead_views.MojoUrl.as_view(), name="get-mojo-url"),
    url(r"^get-xendit-url$", lead_views.XenditUrl.as_view(), name="get-xendit-url"),
    url(r"^get-payoo-form$", lead_views.PayooForm.as_view(), name="get-payoo-form"),
    url(r"^get-payoo-form-discount", lead_views.PayooFormDiscount.as_view(), name="get-payoo-form-discount"),
    url(r"^get-payoo-discount", lead_views.PayooFormDiscount.as_view(), name="get-payoo-discount"),
    url(r"^get-qr-code", lead_views.PayooQRCode.as_view(), name="get-payoo-qr"),
    url(r"^get-shopee-qr-code", lead_views.ShopeeQRCode.as_view(), name="get-shopee-qr"),
    url(r"^get-shopee-code", lead_views.ShopeeCode.as_view(), name="get-shopee"),
    url(r"^new-payment/thank-you/momo", payment_views.MomoReturn.as_view(), name="return_momo_get"),
    url(r"^new-payment/thank-you/mojo", payment_views.MojoReturn.as_view(), name="return_mojo_get"),
    url(r"^new-payment/thank-you/xendit", payment_views.XenditNotify.as_view(), name="return_xendit_get"),
    url(r"^paypal1$", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/paypal", payment_views.PayPal.as_view(), name="paypal1"),
    url(r"^new-payment/thank-you/payoo", payment_views.PayooNotify.as_view(), name="payoo_get"),
    url(r"^new-payment/thank-you/fundiin", payment_views.Fundiin.as_view(), name="fundiin_get"),
    url(r"^thank-you/shopee", payment_views.ShopeeNotify.as_view(), name="shopee_get"),
    url(r"^notify_payoo$", payment_views.PayooNotify.as_view(), name="notify_payoo_post"),
    url(r"^notify_momo$", payment_views.MomoReturn.as_view(), name="notify_momo_post"),
    url(r"^notify_shopee$", payment_views.ShopeeNotify.as_view(), name="notify_shopee_post"),
    url(r"^notify_adyen$", payment_views.AdyenNotify.as_view(), name="notify_adyen_post"),
    url(r"^notify_paypal$", payment_views.PaypalNotify.as_view(), name="notify_paypal_post"),
    url(r"^notify_mojo$", payment_views.MojoNotify.as_view(), name="notify_mojo_post"),
    url(r"^notify_xendit$", payment_views.XenditNotify.as_view(), name="notify_xendit_post"),
    # Stripe
    url(r"^get-stripe-sub_order$", stripe_payment.StripeSubOrder.as_view(), name="get-stripe-sub_order"),
    url(r"^check-discount-stripe-onetime", stripe_payment.StripeOnetimeOrder.as_view(), name="check-discount-stripe"),
    url(r"^notify_stripe_subscription$", stripe_payment.StripeSubNotify.as_view(), name="notify_stripe_sub_post"),
    url(r"^thank-you/sub_stripe", stripe_payment.StripeSubNotify.as_view(), name="notify_stripe_sub_get"),
    url(r"^thank-you/stripe", stripe_payment.StripeNotify.as_view(), name="return_stripe_get"),
    url(r"^notify_stripe$", stripe_payment.StripeNotify.as_view(), name="notify_stripe_post"),
    url(r"^stripe/checkout$", stripe_payment.StripeCheckout.as_view(), name="stripe_checkout"),
    url(r"^stripe/check-lead-source", stripe_payment.AjaxCheckLeadByOrder.as_view(), name="stripe_check_lead_source"),
    # Fundiin
    url(r"^fundiin/update_tags$", views_fundiin.UpdateTag.as_view(), name="fundiin_update_tags"),
    url(r"^fundiin/update_payment$", views_fundiin.UpdateOrder.as_view(), name="fundiin_update_payment"),
    url(r"^fundiin/order_detail", views_fundiin.OrderDetail.as_view(), name="fundiin_order_detail"),

    # ----- Landing page and payment page in one place using Ajax api to save lead (like promotion pages)
    url(r"^quantity-all", landing_views.QuantityPaymentAllPackages.as_view(), name="quantity-payment-all"),
    url(r"^quantity-payment", landing_views.QuantityPayment.as_view(), name="quantity-payment"),
    url(r"^shopping_cart", landing_views.ShoppingCart.as_view(), name="shopping_cart"),
    url(r"^csr", landing_views.CSR.as_view(), name="csr"),
    url(r"^elsa-csr", landing_views.CSR2.as_view(), name="elsa-csr"),

    # --------------------
    # lead views
    url(r"^payment$", lead_views.PaymentCOD.as_view(), name="payment"),  # (only) api (GET) save COD info (leadsForm)
    url(r"^chatbot-payment$", lead_views.ChatbotPayment.as_view(), name="chatbot-momo"),
    url(r"^chatbot-payment-payoo$", lead_views.ChatbotPaymentPayoo.as_view(), name="chatbot-payoo"),
    url(r"^chatbot-payment-cod$", lead_views.ChatbotPaymentCOD.as_view(), name="chatbot-cod"),
    url(r"^chatbot", lead_views.ChatBotView.as_view(), name="chatbot"),
    url(r"^manychat", lead_views.ChatbotManyChat.as_view(), name="manychat"),

    # ----- Landing-page's submit form action: check/save lead into crm & database and render payment page
    url(r"^new-payment$", lead_views.NewPayment.as_view(), name="new-payment"),
    url(r"^new-payment-sendo$", lead_views.NewPaymentSendo.as_view(), name="new-payment-sendo"),
    url(r"^new-payment-vn-aff$", lead_views.NewPaymentVNAffiliate.as_view(), name="new-payment-vn-affiliate"),
    url(r"^new-payment-subscription", lead_views.NewPaymentSubscription.as_view(), name="new-payment-subscription"),
    # just no paypal and cod
    url(r"^payment-noncod$", lead_views.PaymentNonCOD.as_view(), name="new-payment-noncod"),

    url(r"^payment-lead/(.*)$", lead_views.PaymentLead.as_view(), name="payment-lead"),
    url(r"^payment-deal/(.*)$", lead_views.PaymentDeal.as_view(), name="payment-deal"),

    # ----- Ajax api to check and save lead into crm & database
    url(r"^ajax-vat", lead_views.AjaxVat.as_view(), name="ajax-vat"),
    url(r"^ajax-payment", lead_views.AjaxPayment.as_view(), name="ajax-payment"),
    url(r"^ajax-global-lead", lead_views.AjaxGlobalLead.as_view(), name="ajax-global-lead"),
    url(r"^ajax-id-lead", lead_views.AjaxIdLead.as_view(), name="ajax-id-lead"),
    url(r"^ajax-check-lead", lead_views.AjaxCheckLead.as_view(), name="ajax-check-lead"),
    url(r"^check-payment", lead_views.CheckPayment.as_view(), name="check-payment"),
    url(r"^validate-payment", lead_views.ValidatePayment.as_view(), name="validate-payment"),

    # ----- Api for discount
    url(r"^new-payment-discount$", lead_views.NewPaymentDiscount.as_view(), name="new-payment-discount"),
    url(r"^check-discount$", lead_views.DiscountAPI.as_view(), name="check-discount"),
    url(r"^check-discount-multi$", lead_views.DiscountMultiAPI.as_view(), name="check-discount-multi"),
    url(r"^check-discount-paypal$", lead_views.DiscountAPIPaypal.as_view(), name="check-discount-paypal"),
    url(r"^check-discount-mojo$", lead_views.DiscountAPIMojo.as_view(), name="check-discount-mojo"),
    url(r"^check-discount-xendit$", lead_views.DiscountAPIXendit.as_view(), name="check-discount-xendit"),
    url(r"^check-discount-qr$", lead_views.DiscountPayooQRCode.as_view(), name="check-discount-qr"),
    url(r"^check-discount-fundiin$", lead_views.DiscountAPIFundiin.as_view(), name="check-discount-fundiin"),
    url(r"^exchange_crm_id$", baseviews.ExchangeCrm.as_view(), name="exchange_crm_id"),
]
