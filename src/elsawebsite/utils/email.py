import logging

import sendgrid
from django.conf import settings
from sendgrid import SendGridAPIClient, SendGridException

from helper import profile as pf

logger = logging.getLogger(__name__)


def send_mail(to_addrs, subject, body, content_type="text/plain", bcc_to_admins=True):
    logger.info(f'send email to {to_addrs} {subject} {body} {content_type}')
    key = settings.SENDGRID_KEY
    sg = sendgrid.SendGridAPIClient(api_key=key)
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
    else:
        to = [{"email": to_addrs}]
    if not bcc_to_admins:
        data['personalizations'] = [{"to": to}]
    else:
        data['personalizations'] = [{
            "to": to,
            "bcc": [
                {
                    "email": email[1],
                    "name": email[0]
                } for email in settings.ADMINS
            ],
        }]
    ELSA_EMAIL = "support@elsaspeak.io"
    ELSA_EMAIL_NAME = "ELSA"
    EMAIL_SENDER_TEMPLATE = {
        "from": {
            "email": ELSA_EMAIL,
            "name": ELSA_EMAIL_NAME
        }
    }
    data.update(EMAIL_SENDER_TEMPLATE)
    data['subject'] = subject
    data['content'] = [{"type": content_type, "value": body}]

    try:
        res = sg.client.mail.send.post(request_body=data)
        if res.status_code <= 200 or res.status_code >= 300:
            logger.warning(f'Sendgrid fail {res.status_code} {res.headers}')
            if bcc_to_admins:
                send_mail(to_addrs, subject, body, content_type="text/plain", bcc_to_admins=False)
    except Exception as e:
        logger.warning(f"Send Email failed {str(e)} {data}")
        pf.send_email(subject, body, settings.EMAIL_HOST_USER, [to_addrs] if isinstance(to_addrs, str) else to_addrs)


def send_mail_v2(to_addrs, subject, text_body, html_body, tracking_category=(), bcc_to_admins=True):
    logger.info(f'send email to {to_addrs} {subject} {text_body}')
    key = settings.SENDGRID_KEY
    sg = sendgrid.SendGridAPIClient(api_key=key)
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
    else:
        to = [{"email": to_addrs}]

    if not bcc_to_admins:
        data['personalizations'] = [{"to": to}]
    else:
        data['personalizations'] = [{
            "to": to,
            "bcc": [
                {
                    "email": email[1],
                    "name": email[0]
                } for email in settings.ADMINS
            ],
        }]
    ELSA_EMAIL = "support@elsaspeak.io"
    ELSA_EMAIL_NAME = "ELSA"
    EMAIL_SENDER_TEMPLATE = {
        "from": {
            "email": ELSA_EMAIL,
            "name": ELSA_EMAIL_NAME
        }
    }
    data.update(EMAIL_SENDER_TEMPLATE)
    data['subject'] = subject
    data['content'] = [{"type": "text/plain", "value": text_body}, {"type": "text/html", "value": html_body}]
    if tracking_category:
        tracking_data = {
            "tracking_settings": {
                "click_tracking": {
                    "enable": True,
                    "enable_text": True
                },
                "open_tracking": {
                    "enable": True,
                    "substitution_tag": "%opentrack"
                }
            }
        }
        data["categories"] = tracking_category
        data['tracking_settings'] = tracking_data
    try:
        res = sg.client.mail.send.post(request_body=data)
        if res.status_code <= 200 or res.status_code >= 300:
            logger.warning(f'Sendgrid fail {res.status_code} {res.headers}')
            if bcc_to_admins:
                send_mail_v2(to_addrs, subject, text_body, html_body, tracking_category=(), bcc_to_admins=False)
    except Exception as e:
        logger.warning(f"Send Email V2 failed {str(e)} {data}")
        pf.send_email(subject, text_body, settings.EMAIL_HOST_USER,
                      [to_addrs] if isinstance(to_addrs, str) else to_addrs,
                      html=html_body)


def send_mail_v3(to_addrs, subject, text_body, html_body, tracking_category=(), bcc_to_admins=True, cc_to_b2bsupport=True, from_addr="support@elsaspeak.io"):
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
        if to_addrs[0] == 'b2bsupport@elsanow.io':
            cc_to_b2bsupport = False
    else:
        to = [{"email": to_addrs}]
        if to_addrs == 'b2bsupport@elsanow.io':
            cc_to_b2bsupport = False

    if not bcc_to_admins:
        if not cc_to_b2bsupport:
            data['personalizations'] = [{"to": to}]
        else:
            data['personalizations'] = [{
                "to": to,
                "cc": [
                    {
                        "email": 'b2bsupport@elsanow.io',
                        "name": 'B2B SUPPORT'
                    }
                ],
            }]
    else:
        if not cc_to_b2bsupport:
            data['personalizations'] = [{
                "to": to,
                "bcc": [
                    {
                        "email": email[1],
                        "name": email[0]
                    } for email in settings.ADMINS
                ],
            }]
        else:
            data['personalizations'] = [{
                "to": to,
                "bcc": [
                    {
                        "email": email[1],
                        "name": email[0]
                    } for email in settings.ADMINS
                ],
                "cc": [
                    {
                        "email": 'b2bsupport@elsanow.io',
                        "name": 'B2B SUPPORT'
                    }
                ],
            }]
    ELSA_EMAIL = from_addr
    ELSA_EMAIL_NAME = "ELSA"
    EMAIL_SENDER_TEMPLATE = {
        "from": {
            "email": ELSA_EMAIL,
            "name": ELSA_EMAIL_NAME
        }
    }
    data.update(EMAIL_SENDER_TEMPLATE)
    data['subject'] = subject
    data['content'] = [{"type": "text/plain", "value": text_body}, {"type": "text/html", "value": html_body}]
    if tracking_category:
        tracking_data = {
            "tracking_settings": {
                "click_tracking": {
                    "enable": True,
                    "enable_text": True
                },
                "open_tracking": {
                    "enable": True,
                    "substitution_tag": "%opentrack"
                }
            }
        }
        data["categories"] = tracking_category
        data['tracking_settings'] = tracking_data
    try:
        sg = SendGridAPIClient(api_key=settings.SENDGRID_KEY_B2B)
        sg.send(data)
    except SendGridException as send_error:
        logger.warning(f"Send Email V3 failed {str(send_error)} {data}")
        pf.send_email(subject, text_body, settings.EMAIL_HOST_USER,
                      [to_addrs] if isinstance(to_addrs, str) else to_addrs,
                      html=html_body)


@pf.run_async_in_thread
def send_mail_v2_user(from_address, to_addrs, subject, text_body, html_body, tracking_category=()):
    print(f'send email to {to_addrs} {subject} {text_body}')
    key = settings.SENDGRID_KEY
    sg = sendgrid.SendGridAPIClient(api_key=key)
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
    else:
        to = [{"email": to_addrs}]

    data['personalizations'] = [{"to": to}]
    ELSA_EMAIL = "support@elsaspeak.io"
    ELSA_EMAIL_NAME = "ELSA"
    # EMAIL_SENDER_TEMPLATE = {
    #     "from": {
    #         "email": ELSA_EMAIL,
    #         "name": ELSA_EMAIL_NAME
    #     }
    # }
    EMAIL_SENDER_TEMPLATE = {
        "from": {
            "email": ELSA_EMAIL,
            "name": from_address.split('@')[0]
        }
    }
    data.update(EMAIL_SENDER_TEMPLATE)
    data['subject'] = subject
    data['content'] = [{"type": "text/plain", "value": text_body}, {"type": "text/html", "value": html_body}]
    data['reply_to'] = {
        "email": from_address,
        "name": from_address.split('@')[0]
    }

    if tracking_category:
        tracking_data = {
            "tracking_settings": {
                "click_tracking": {
                    "enable": True,
                    "enable_text": True
                },
                "open_tracking": {
                    "enable": True,
                    "substitution_tag": "%opentrack"
                }
            }
        }
        data["categories"] = tracking_category
        data['tracking_settings'] = tracking_data
    try:
        res = sg.client.mail.send.post(request_body=data)
        if res.status_code <= 200 or res.status_code >= 300:
            logger.error(f'Sendgrid fail {res.status_code} {res.headers}')
    except Exception as e:
        logger.warning(f"Send Email v2 user failed {str(e)} {data}")
        pf.send_email(subject, text_body, from_address,
                      [to_addrs] if isinstance(to_addrs, str) else to_addrs,
                      html=html_body)


@pf.run_async_in_thread  # to avoid customers have to wait to long
def send_mail_async(*args, **kwargs):
    return send_mail(*args, **kwargs)


@pf.run_async_in_thread  # to avoid customers have to wait to long
def send_mail_v2_async(*args, **kwargs):
    return send_mail_v2(*args, **kwargs)


@pf.run_async_in_thread  # to avoid customers have to wait to long
def send_mail_v3_async(*args, **kwargs):
    return send_mail_v3(*args, **kwargs)
