---
name: local-payment-flow
description: Navigates ELSA website local payment flows—Zoho leads, discount/order APIs, Vietnam and regional gateways (Momo, Payoo, 2C2P, Shopee, VNPay, PayPal variants), and return/notify handlers. Use when changing payment pages, CRM lead submission, voucher/discount checks, gateway callbacks, or country-specific checkout in this Django project.
---

# Local payment flow (ELSA website)

## When to use

Apply when work touches: landing or payment pages that create or reuse a CRM lead, discount or package pricing APIs, order/session creation for local gateways, or IPN/return URLs for Southeast Asia and related markets.

## End-to-end flow (mental model)

1. **Lead** — User submits a form (or AJAX). The app persists lead data and creates or updates a Zoho CRM lead; frontend receives a `record_id` / CRM id for later steps.
2. **Payment page** — User picks a method. Discount and eligibility are validated via discount APIs; orders/sessions are created or updated through the payment portal layer.
3. **Completion** — Gateway calls **notify** (server-to-server) and/or user hits **return/thank-you** URLs. Backend updates order status, CRM (e.g. lead → deal), and post-payment actions (email, vouchers).

Match new behavior to existing patterns in the files listed below; do not invent parallel URL schemes without checking `urls_payment.py`.

## Where to look first

| Concern | Primary location |
|--------|-------------------|
| Form → lead, render payment (`new-payment`, AJAX lead) | `src/elsawebsite/crm_views.py` |
| Discount / pay-now checks per method or country | `src/elsawebsite/payment/voucher_discount_api.py` |
| Order models, tweaks, session combine/create | `src/elsawebsite/utils/payment_portal.py` |
| Vietnam + many regional gateway views (Momo, Payoo, 2C2P, PayPal, …) | `src/elsawebsite/payment/vietnam_payment.py` |
| Payment URL routing | `src/elsawebsite/urls_payment.py` |
| Zoho CRM API | `src/elsawebsite/utils/zoho.py` |
| VN-specific landings / quantity flows | `src/elsawebsite/landing_views_vn.py` |

## Working conventions

- **URLs**: Register new payment or callback routes in `urls_payment.py` and name them consistently with existing `notify_*` / `thank-you` patterns.
- **Country variants**: Several “Vietnam” modules also host return handlers for other countries (e.g. PayPal regional subclasses); confirm the class and URL before changing shared logic.
- **Templates / static**: Country-specific UI often lives under `src/templates/` and `src/static/`; trace from the view class to the template context.

## Deeper map

For route names, more modules, and subscription-related entry points, see [reference.md](reference.md).
