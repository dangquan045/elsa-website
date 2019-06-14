import requests
import json
import logging

from django.template.loader import get_template
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.core.mail import send_mail


def send_email(name, to_email, voucher_list, discount_code, country):
    if (country == 'VN'):
        plaintext = get_template('emails/payment-new/voucher-vn.txt')
        htmly = get_template('emails/payment-new/voucher-vn.html')
    elif (country == 'JP'):
        plaintext = get_template('emails/payment-new/voucher-jp.txt')
        htmly = get_template('emails/payment-new/voucher-jp.html')
    else:
        plaintext = get_template('emails/payment-new/voucher-en.txt')
        htmly = get_template('emails/payment-new/voucher-en.html')

    d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email}
    subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
    to_list = ['hung@elsanow.io', to_email]
    try:
        text_content = plaintext.render(d)
        html_content = htmly.render(d)
        msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
        msg.attach_alternative(html_content, "text/html")
        msg.send()
    except Exception as e:
        logging.debug("Send Email failed: ", e)
        print("Send Email failed: ", e)


def login_to_fpt():
    FPT_LOGIN_URL = 'http://elsa.cuachungta.com/api/v1/login'
    body = {"email": 'admin@gmail.com', "password": '123456'}
    response = requests.post(FPT_LOGIN_URL, json=body)
    token = False
    if (json.loads(response.text)['status'] == 'success'):
        token = json.loads(response.text)['data']['token']
    return token


def send_to_fpt(name, email, voucher_list, phone, membership, payment_method):
    token = login_to_fpt()
    if token:
        for voucher in voucher_list:
            FPT_API_URL = 'http://elsa.cuachungta.com/api/v1/orders/create-order'
            body = {"phone": phone, "payment_method": payment_method, "email": email, "name": name, "payment_status": 1,
                    "delivery_status_code": 0, "product_code": membership, "voucher_code": voucher}
            headers = {"Authorization": 'Bearer %s' % token}
            response = requests.post(FPT_API_URL, headers=headers, json=body)