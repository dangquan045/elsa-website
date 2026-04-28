---
name: new-payment-gateway-integration
description: Step-by-step guide for integrating a new payment gateway into the ELSA website Django project. Use when adding a new payment method, creating a new gateway integration, or scaffolding payment models/views/URLs for a new country or provider (e.g. JKOPay, AFTEE, PagSeguro, 2C2P, PayPal regional).
---

# Integrating a new payment gateway

## When to use

Apply when adding a brand-new payment provider or a new regional variant of an existing provider to this Django project. The flow always touches the same set of files in a predictable order.

## Prerequisites

Before starting, confirm with the user:
1. **Gateway name** and **method prefix** (e.g. `jkopay-tw`, `aftee-tw`, `pagseguro-br`).
2. **Country code** and **default currency** (e.g. `TW` / `TWD`).
3. **Default discount code** for that market (e.g. `TWTELTW`).
4. **Gateway API details**: base URL, authentication scheme (API key + secret, OAuth, etc.), entry/checkout endpoint, and inquiry/verification endpoint. The official documentation for integration given.
5. **Environment variables** the gateway requires.

## Integration steps (7 files, in order)

### Step 1 — Settings (`src/elsawebsite/settings.py`)

Add env-driven config variables near the existing gateway blocks (after the last gateway section, before `# Hardcoded values`).

```python
# <GatewayName> info
GATEWAY_API_URL = os.getenv('GATEWAY_API_URL')
GATEWAY_API_KEY = os.getenv('GATEWAY_API_KEY')
GATEWAY_SECRET_KEY = os.getenv('GATEWAY_SECRET_KEY')
GATEWAY_STORE_ID = os.getenv('GATEWAY_STORE_ID')  # if applicable
```

### Step 2 — Order model (`src/payoo/models.py`)

Add a new model that subclasses `PaymentOrder`. Place it after the last order model.

```python
class <GatewayName>Order(PaymentOrder):
    pass
```

Then generate and apply the migration:

```bash
python manage.py makemigrations payoo
python manage.py migrate
```

### Step 3 — Payment portal / Tweak (`src/elsawebsite/utils/payment_portal.py`)

1. **Import** the new model at the top (add to the existing `from payoo.models import ...` line).
2. **Create a `*Tweak` class** that extends `VNTweak`. Place it after the last existing Tweak class.

The Tweak class needs:
- `_model` — the new order model.
- `_prefix` — the method prefix string.
- `generate_<gateway>_params(...)` — creates the order via `combine_info` / `create_order_no`, calls the gateway entry/checkout API, returns `{"checkout_url": ..., "order_no": ..., "status": "OK"}` on success.
- (optional) A static **inquiry method** if the gateway supports server-side payment verification.
- (optional) A static **signature helper** if the gateway requires HMAC or checksum signing.

Follow the same parameter signature as the existing Tweaks:

```python
def generate_<gateway>_params(self, crm_id, membership, amount, currency,
                              order_description, discount_code, email, phone, name,
                              data_type='LEAD', price_reducing_code='', lead_source='',
                              check_external_vouchers=[], combo=False, **kwargs):
```

See [reference.md](reference.md) for the full template.

### Step 4 — Discount API (`src/elsawebsite/payment/voucher_discount_api.py`)

Add a `DiscountAPI<GatewayName>` class extending `DiscountMultiAPI`. Place it near the existing gateway discount classes.

Key attributes:
- `default_currency` — lowercase (e.g. `'twd'`).
- `gen_payment_params = False` — if the Tweak class generates params itself.

Override `generate_payment_params(self, is_valid, new_price, order_description, data)` and delegate to the Tweak's generate method. See [reference.md](reference.md) for the template.

### Step 5 — Return/Notify view (`src/elsawebsite/payment/vietnam_payment.py`)

1. **Import** the new Tweak at the top (add to the existing `from elsawebsite.utils.payment_portal import ...` line).
2. **Create a return view class** extending `BasePaymentMultiVN`. Place it after the last existing return class.

Required class attributes:
```python
class <GatewayName>Return(BasePaymentMultiVN):
    _tweak = <GatewayName>Tweak
    _method = '<method-prefix>'
    _country_code = '<CC>'
    _default_currency = '<CUR>'
    _default_discount_code = '<CODE>'
```

Required methods:
- **`get(self, request)`** — handle user redirect back from gateway; look up order by `order_no` query param, render success or fail template.
- **`process_payment_success(self, request, data_post, is_rerun=False)`** — verify the payment (use inquiry API if available), extract transaction details, delegate to `self.success_payment()` or `self.success_payment_upgrade()`.
- **`post(self, request)`** — handle server-to-server notify callback; parse JSON or form body, call `process_payment_success`, return HTTP 200/400.

### Step 6 — URL routes (`src/elsawebsite/urls_payment.py`)

Register three new URL patterns:

```python
# In the notify section
url(r"^notify_<gateway>$", vietnam_payment.<GatewayName>Return.as_view(), name="notify_<gateway>_post"),

# In the thank-you section
url(r"^thank-you/<gateway>", vietnam_payment.<GatewayName>Return.as_view(), name="<gateway>-<country>-get"),

# In the check-discount section
url(r"^check-discount-<gateway>-<country>$", voucher_discount_api.DiscountAPI<GatewayName>.as_view(), name="check-discount-<gateway>-<country>"),
```

### Step 7 — Deployment checklist

- [ ] Set the new `GATEWAY_*` environment variables in all environments.
- [ ] Run the new migration on the database.
- [ ] Verify the notify and return URLs are accessible and match the gateway's webhook config.
- [ ] Confirm the frontend payment page calls the new `check-discount-<gateway>-<country>` endpoint.

## File change summary

| # | File | What to add |
|---|------|-------------|
| 1 | `src/elsawebsite/settings.py` | Env vars for the gateway |
| 2 | `src/payoo/models.py` | `<Name>Order(PaymentOrder)` |
| 3 | `src/payoo/migrations/` | Auto-generated migration |
| 4 | `src/elsawebsite/utils/payment_portal.py` | `<Name>Tweak(VNTweak)` with entry + inquiry + signing |
| 5 | `src/elsawebsite/payment/voucher_discount_api.py` | `DiscountAPI<Name>(DiscountMultiAPI)` |
| 6 | `src/elsawebsite/payment/vietnam_payment.py` | `<Name>Return(BasePaymentMultiVN)` with GET/POST |
| 7 | `src/elsawebsite/urls_payment.py` | notify, thank-you, check-discount routes |

## Conventions

- **Method prefix**: lowercase, hyphenated, includes country suffix (e.g. `jkopay-tw`, `pagseguro-br`).
- **Naming**: Model = `<Name>Order`, Tweak = `<Name>Tweak`, View = `<Name>Return`, DiscountAPI = `DiscountAPI<Name>`.
- **URL patterns**: follow existing `notify_*` / `thank-you/*` / `check-discount-*` naming.
- **Imports**: append to the existing multi-line import statements rather than adding new import lines.
- **Error handling**: always wrap gateway API calls in try/except, log with `logger.exception(...)`, and call `capture_exception(e)` from `observability.otel`.

## Deeper reference

For full code templates and an annotated example based on the JKOPay integration, see [reference.md](reference.md).
