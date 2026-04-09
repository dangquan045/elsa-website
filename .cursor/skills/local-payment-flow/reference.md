# Local payment flow — reference map

## URL configuration

- **`src/elsawebsite/urls_payment.py`** — Central list for Stripe, Vietnam/regional gateways, landings (`quantity-payment`, `shopping_cart`, CSR), CRM lead endpoints (`new-payment`, `ajax-payment`, …), and discount APIs (`check-discount*`, country-specific PayPal/Aftee/2C2P variants).

## Lead and payment page entry

- **`src/elsawebsite/crm_views.py`** — `BaseLeadView`, `NewPayment`, `AjaxPayment`, `PaymentLead`, `PaymentDeal`, COD/non-COD variants, chatbot/manychat lead paths, validation endpoints.
- **`src/elsawebsite/subscribes_views.py`** — Subscription package POST; ties into `NewPaymentSubscription` for registration-style flows.

## Discount and order APIs

- **`src/elsawebsite/payment/voucher_discount_api.py`** — `DiscountAPI`, `DiscountMultiAPI`, country/method-specific subclasses (e.g. 2C2P Vietnam, PayPal Thailand/Taiwan/Brazil, Aftee, chatbot payment).

## Order persistence and gateway tweaks

- **`src/elsawebsite/utils/payment_portal.py`** — `VietnamOrder`, PayPal/2C2P/Shopee order models, `*Tweak` classes that combine CRM id + session + gateway payloads.

## Gateway implementations and callbacks

- **`src/elsawebsite/payment/vietnam_payment.py`** — Large module: Momo, Payoo, Shopee, VNPay, 2C2P (VN/ID), Fundiin, regional PayPal return/notify classes, etc.
- **`src/elsawebsite/payment/stripe_payment.py`**, **`paypal_payment.py`** — Global card/PayPal paths referenced from `urls_payment.py`.

## CRM

- **`src/elsawebsite/utils/zoho.py`** — Lead/deal and related CRM operations used from views and payment completion paths.

## Vietnam landing / cart flows

- **`src/elsawebsite/landing_views_vn.py`** — Quantity payment, shopping cart, CSR views wired in `urls_payment.py`.

## Frontend hints

- Templates: e.g. `src/templates/vn/payment/` for Vietnam payment sections.
- Scripts: e.g. `src/static/assets/v2/scripts/` for client-side payment helpers (trace from template `script` includes).
