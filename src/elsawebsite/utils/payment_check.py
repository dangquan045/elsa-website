import hashlib
import hmac
import json
import uuid

import requests
from django.conf import settings

from elsawebsite.utils import payment_portal


def check_momo_order(order_id, request_id=None):
    if request_id is None:
        request_id = str(uuid.uuid4())
    partner_code = settings.MOMO_PARTNER_CODE
    access_key = settings.MOMO_ACCESS_KEY
    serect_key = settings.MOMO_SECRET_KEY
    momo_endpoint = settings.MOMO_CHECKING_ENDPOINT  # 'https://payment.momo.vn/v2/gateway/api/query'
    raw_signature = f'accessKey={access_key}&orderId={order_id}&partnerCode={partner_code}&requestId={request_id}'
    h = hmac.new(serect_key.encode(), raw_signature.encode(), hashlib.sha256)
    signature = h.hexdigest()
    body = {
        "partnerCode": str(partner_code),
        "requestId": str(request_id),
        "orderId": str(order_id),
        "signature": str(signature),
        "lang": "en"
    }
    response = requests.post(momo_endpoint, json=body)
    if response.status_code == 200:
        return [order_id, response.json()]
    return None


def check_payoo_order(order_id, purchase_date):
    """
    ResponseCode 0 : Success | 3 : Partner ID does not exist | 8 : Order number does not exist
    OrderStatus 1: Suspended | 3: Cancelled | 0: Processing | 2: Shipping | 4: Finished
    Noted: The transaction status that Partner can deliver goods/service to Consumer are: 0; 2; 4
    """
    headers = {
        'APIUsername': settings.API_USERNAME_PAYOO,
        'APIPassword': settings.API_PASSWORD_PAYOO,
        'APISignature': settings.API_SIGNATURE_PAYOO,
        'Content-Type': 'application/json'
    }
    request_data = {
        "ShopID": settings.PAYOO_SHOP_ID,
        "OrderID": order_id,
        "PurchaseDate": purchase_date,
    }
    string_request = json.dumps(request_data)
    payoo_key = settings.PAYOO_KEY.encode()
    signature = hashlib.sha512(payoo_key + string_request.encode()).hexdigest()
    try:
        response = requests.post(
            url=f"{settings.URL_PAYOO}/GetOrderInfo",
            headers=headers,
            json={
                "RequestData": string_request,
                "Signature": signature
            },
            verify=False
        )
        if response.status_code == 200:
            return [order_id, response.json()]
    except:
        return None
    return None


def check_shopee_order(order_no, amount, method):
    # Transaction processing: status = 2
    # Transaction successful: status = 3
    # Transaction failed: status = 4
    return payment_portal.get_shopee_pay_status(order_no, amount, method)
