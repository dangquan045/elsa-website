# New payment gateway integration — reference templates

Annotated code templates for each step. Replace `<Gateway>` / `<gateway>` / `<GATEWAY>` with the actual name (e.g. `JKOPay` / `jkopay` / `JKOPAY`).

---

## 1. Settings template

```python
# <Gateway> OnlinePay info
<GATEWAY>_API_URL = os.getenv('<GATEWAY>_API_URL')
<GATEWAY>_API_KEY = os.getenv('<GATEWAY>_API_KEY')
<GATEWAY>_SECRET_KEY = os.getenv('<GATEWAY>_SECRET_KEY')
<GATEWAY>_STORE_ID = os.getenv('<GATEWAY>_STORE_ID')       # only if needed
```

Place after the last gateway config block, before `# Hardcoded values`.

---

## 2. Order model template

```python
# In src/payoo/models.py — after the last Order subclass

class <Gateway>Order(PaymentOrder):
    pass
```

Then run:

```bash
python manage.py makemigrations payoo
python manage.py migrate
```

---

## 3. Tweak class template (`payment_portal.py`)

### Import (add to existing line)

```python
from payoo.models import ..., <Gateway>Order
```

### Class

```python
class <Gateway>Tweak(VNTweak):
    _model = <Gateway>Order
    _prefix = '<gateway>-<cc>'       # e.g. 'jkopay-tw'

    def generate_<gateway>_params(self, crm_id, membership, amount, currency,
                                  order_description, discount_code, email, phone, name,
                                  data_type='LEAD', price_reducing_code='', lead_source='',
                                  check_external_vouchers=[], combo=False, **kwargs):

        is_upgrade = kwargs.get('is_upgrade', False)
        user_id = kwargs.get('user_id', '')
        site_code = kwargs.get('site_code', '')

        session = <Gateway>Tweak.combine_info(
            crm_id, membership, name, phone, email, data_type,
            discount_code, price_reducing_code, lead_source,
        )
        order_no = <Gateway>Tweak.create_order_no(crm_id, session=session, data={
            "crm_id": crm_id,
            "membership": membership,
            "name": name,
            "email": email,
            "phone": phone,
            "discount_code": discount_code,
            "price_reducing_code": price_reducing_code,
            "lead_source": lead_source,
            "amount": amount,
            "check_external_vouchers": check_external_vouchers,
            "actual_amount": amount,
            "currency": currency,
            "combo": combo,
            "data_type": data_type,
            "order_description": order_description,
            "method": self._prefix,
            "is_upgrade": is_upgrade,
            "user_id": user_id,
            "site_code": site_code,
        })

        return_url = f"{settings.DOMAIN}/payment/thank-you/<gateway>?order_no={order_no}"
        result_url = f"{settings.DOMAIN}/payment/notify_<gateway>"

        try:
            # --- Validate config ---
            if not settings.<GATEWAY>_API_KEY or not settings.<GATEWAY>_SECRET_KEY:
                missing = [k for k, v in {
                    '<GATEWAY>_API_KEY': settings.<GATEWAY>_API_KEY,
                    '<GATEWAY>_SECRET_KEY': settings.<GATEWAY>_SECRET_KEY,
                }.items() if not v]
                logger.error(f"<Gateway> config missing: {', '.join(missing)}")
                return {"message": f"<Gateway> config missing: {', '.join(missing)}"}

            # --- Build payload (gateway-specific) ---
            payload = {
                # ... gateway-specific fields ...
            }

            # --- Sign request (gateway-specific) ---
            digest = <Gateway>Tweak.gen_signature(...)

            # --- Call gateway entry/checkout API ---
            headers = {
                "Content-Type": "application/json",
                "api-key": settings.<GATEWAY>_API_KEY,
                "digest": digest,
            }
            response = requests.post(
                settings.<GATEWAY>_API_URL + '/entry-endpoint',
                headers=headers,
                json=payload,       # or data=payload_str.encode('utf-8')
                timeout=(4, 8),
            )
            response_data = response.json()

            if response.status_code != 200:
                logger.error(f"<Gateway> entry failed: {response.status_code} {response.text}")
                return {"message": response_data.get('message', response.text)}

            # --- Extract checkout URL ---
            payment_url = response_data.get('payment_url')  # gateway-specific key
            return {
                "checkout_url": payment_url,
                "order_no": order_no,
                "status": "OK",
            }
        except Exception as e:
            logger.exception(f"Fail entry with <Gateway>: {str(e)}")
            capture_exception(e)
            return {"message": str(e)}

    @staticmethod
    def <gateway>_inquiry_order(platform_order_ids):
        """Verify payment status via gateway inquiry API."""
        try:
            # Build query/payload, sign, call GET/POST inquiry endpoint
            # Return parsed response
            ...
        except Exception as e:
            logger.exception(f"Fail inquiry with <Gateway>: {str(e)}")
            capture_exception(e)
            return {"message": str(e)}

    @staticmethod
    def gen_signature(payload):
        """HMAC-SHA256 (or gateway-specific) signature."""
        return hmac.new(
            settings.<GATEWAY>_SECRET_KEY.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256,
        ).hexdigest()
```

---

## 4. Discount API template (`voucher_discount_api.py`)

```python
class DiscountAPI<Gateway>(DiscountMultiAPI):
    default_currency = '<cur>'        # lowercase, e.g. 'twd'
    gen_payment_params = False

    def generate_payment_params(self, is_valid, new_price, order_description, data):
        amt = int(new_price)          # or two_decimal_number(new_price) depending on gateway
        crm_id = data["crm_id"]
        if not crm_id or crm_id == 'false':
            crm_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        if data['web_tracking_lead_source']:
            self.save_web_tracking_lead_source(
                crm_id, data['web_tracking_lead_source'],
                **{k: data[k] for k in data if k not in ['crm_id', 'web_tracking_lead_source']},
            )
        self.mark_using_unique_internal_voucher(data['voucher'])

        return payment_portal.<Gateway>Tweak().generate_<gateway>_params(
            data['crm_id'], data['membership'], amt,
            currency_mapping(data['currency']),
            order_description,
            data['discount_code'], data['email'], data['phone'], data['name'],
            data['type'],
            price_reducing_code=data['voucher'],
            lead_source=data['lead_source'],
            check_external_vouchers=data['check_external_vouchers'],
            combo=data.get('combo'),
            is_upgrade=data['is_upgrade'],
            user_id=data.get('user_id', ''),
            site_code=data.get('site_code', ''),
        )
```

---

## 5. Return/Notify view template (`vietnam_payment.py`)

### Import (add to existing line)

```python
from elsawebsite.utils.payment_portal import ..., <Gateway>Tweak
```

### View class

```python
class <Gateway>Return(BasePaymentMultiVN):
    _tweak = <Gateway>Tweak
    _method = '<gateway>-<cc>'
    _country_code = '<CC>'
    _default_currency = '<CUR>'
    _default_discount_code = '<DISCOUNT_CODE>'

    def get(self, request):
        """User redirect back from gateway (thank-you page)."""
        order_id = request.GET.get('order_no')
        country = self._country_code
        fail_template = self.get_fail_template(country)

        if order_id:
            data = self._tweak.get_data(order_id)
            if data:
                encrypt_order_email_md5(order_id, self._tweak)
                return self._render(
                    request, order_id, data['discount_code'],
                    data['actual_amount'], data['crm_id'], self._method.lower(),
                    c_email=data['email'], c_phone=data['phone'],
                    country=self._country_code,
                    is_upgrade=data['is_upgrade'],
                    membership=data['membership'],
                )
        return render(request, fail_template,
                      {"error_message": "Your payment did not go through. Please try again"})

    def process_payment_success(self, request, data_post, is_rerun=False):
        """Verify and process a successful payment."""
        # 1. Extract order_no from gateway callback payload
        order_no = data_post.get('<gateway_order_id_field>')
        if not order_no:
            logger.warning(f'{self._method} :: order_no not found: {data_post}')
            return ['order_no not found in data_post!']

        # 2. (Optional) Call inquiry API to verify payment
        inquiry_data = <Gateway>Tweak.<gateway>_inquiry_order(order_no)
        if inquiry_data.get('result') != '<success_code>':
            return [f'inquiry_failed: {inquiry_data.get("message", "")}']

        # 3. Extract amount, currency, transaction info from inquiry/callback
        amount = ...
        currency = ...

        # 4. Check for existing voucher (idempotency)
        try:
            voucher_list = voucher_util.get_voucher_list(order_no)
        except Exception:
            logger.exception(f"No voucher created for: {order_no}. Will create new one.")
            voucher_list = False

        if not voucher_list:
            quantity = 1
            device = ''
            method = self._method

            payment_info = {
                'data': data_post,       # or transaction_info
                'data_order': self._tweak.get_data(order_no),
            }
            if not payment_info['data_order']:
                return ['data_order not found!']

            # 5. Unpack order data
            d = payment_info['data_order']
            crm_id = d['crm_id']
            membership = d['membership']
            phone = d['phone']
            payer_email = d['email']
            discount_code = d['discount_code'] or self._default_discount_code
            price_reducing_code = d['price_reducing_code']
            data_type = d['data_type']
            name = d['name']
            lead_source = d['lead_source']
            is_upgrade = d.get('is_upgrade', False)
            if is_rerun:
                is_upgrade = False

            # 6. Delegate to success handler
            if is_upgrade:
                voucher_list = self.success_payment_upgrade(
                    order_no, crm_id, data_type, name, self._country_code,
                    payer_email, phone, lead_source, discount_code, membership,
                    quantity, amount, self._default_currency.lower(), device, method,
                    payment_info,
                )
            else:
                voucher_list = self.success_payment(
                    order_no, crm_id, data_type, name, self._country_code,
                    payer_email, phone, lead_source, discount_code, price_reducing_code,
                    membership, quantity, amount, self._default_currency.lower(),
                    device, method, payment_info,
                    check_voucher_created=False, is_rerun=is_rerun,
                )
        return voucher_list

    def post(self, request):
        """Server-to-server notify callback."""
        try:
            try:
                data_post = json.loads(request.body.decode('utf-8'))
            except Exception:
                data_post = request.POST.dict()
            logger.info(f'<Gateway> notify info: {data_post}')
            result = self.process_payment_success(request, data_post)
            return HttpResponse(
                content=",".join(
                    x.decode() if isinstance(x, bytes) else str(x) for x in result
                ),
                status=200,
            )
        except Exception as e:
            logger.exception(f'{self._method} Post :: {data_post}')
            return HttpResponse(content=str(e), status=400)
```

---

## 6. URL routes template (`urls_payment.py`)

Add these three entries in the appropriate sections:

```python
# Notify section (server-to-server callbacks)
url(r"^notify_<gateway>$", vietnam_payment.<Gateway>Return.as_view(), name="notify_<gateway>_post"),

# Thank-you section (user return)
url(r"^thank-you/<gateway>", vietnam_payment.<Gateway>Return.as_view(), name="<gateway>-<cc>-get"),

# Discount API section
url(r"^check-discount-<gateway>-<country>$", voucher_discount_api.DiscountAPI<Gateway>.as_view(), name="check-discount-<gateway>-<country>"),
```

---

## Real example: JKOPay (Taiwan)

| Placeholder | JKOPay value |
|-------------|-------------|
| `<Gateway>` | `JKOPay` |
| `<gateway>` | `jkopay` |
| `<GATEWAY>` | `JKOPAY` |
| `<cc>` / `<CC>` | `tw` / `TW` |
| `<CUR>` / `<cur>` | `TWD` / `twd` |
| `<DISCOUNT_CODE>` | `TWTELTW` |
| `_prefix` | `jkopay-tw` |
| Settings vars | `JKOPAY_API_URL`, `JKOPAY_API_KEY`, `JKOPAY_SECRET_KEY`, `JKOPAY_STORE_ID` |
| Entry endpoint | `POST /platform/entry` |
| Inquiry endpoint | `GET /platform/inquiry?platform_order_ids=...` |
| Signing | HMAC-SHA256 of JSON payload (entry) or query string (inquiry) |

The full JKOPay implementation is on branch `feat/AQSN-4989/JKOPay-payment-method-integration` and can be used as a reference diff.
