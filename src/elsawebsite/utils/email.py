import sendgrid
import logging


logger = logging.getLogger('logdna')


def send_mail(to_addrs, subject, body, content_type="text/plain"):
    key = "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" #XXX put to config
    sg = sendgrid.SendGridAPIClient(api_key=key)
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
    else:
        to = [{"email": to_addrs}]

    data['personalizations'] = [{"to": to}]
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

    res = sg.client.mail.send.post(request_body=data)
    if res.status_code <= 200 or res.status_code >= 300:
        logger.error(f'Sendgrid fail {res.status_code} {res.headers}')


def send_mail_v2(to_addrs, subject, text_body, html_body):
    key = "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" #XXX put to config
    sg = sendgrid.SendGridAPIClient(api_key=key)
    data = dict()
    if type(to_addrs) in (list, tuple):
        to = [{"email": to_addr} for to_addr in to_addrs]
    else:
        to = [{"email": to_addrs}]

    data['personalizations'] = [{"to": to}]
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

    res = sg.client.mail.send.post(request_body=data)
    if res.status_code <= 200 or res.status_code >= 300:
        logger.error(f'Sendgrid fail {res.status_code} {res.headers}')
