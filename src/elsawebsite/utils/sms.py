import boto3
import logging
from django.conf import settings
from elsawebsite.utils import FPT
import requests
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException


client = boto3.client(
    "sns", region_name="us-east-1",
     aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
)
logger = logging.getLogger(__name__)


class SMS:
    @staticmethod
    def format_vn_phone(phone):
        _ = phone.replace(' ', '')
        while _[0] == '0':
            _ = _[1:]
        if len(_) <= 8:
            logger.error(f'Invalid phone {phone}')
            return ''
        if _[0] == '+':
            if _[1:3] != '84':
                logger.error(f'Invalid phone {phone}')
                return ''
            else:
                return _
        elif len(_) < 11:
            return f'+84{_}'
        elif _[:2] == '84':
            return f'+{_}'
        logger.error(f'Invalid phone {phone}')
        return ''

    @staticmethod
    def check_format_e164(phone):
        'regex = /^\+(?:[0-9] ?){6,14}[0-9]$/;'
        return phone

    @staticmethod
    def sms_to(phone, message):
        payload = {
            "message": message,
            "to": phone,
            # "sender_id": "+84814538798",
        }
        if phone.startswith('+44'):  # UK - not allow international long code -> use Alphanumeric Sender IDs
            payload['sender_id'] = settings.SMS_ALPHANUMERIC_SENDER_IDS
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {settings.SMS_TO_KEY}'
        }
        res = requests.post("https://api.sms.to/sms/send", json=payload, headers=headers)
        logger.info(f'sms.to {res.text}')
        data = res.json()
        return data['success']

    @staticmethod
    def twilio(phone, message):
        account_sid = settings.TWILIO_SID
        auth_token = settings.TWILIO_TOKEN
        client = Client(account_sid, auth_token)
        from_ = '+19099134771'
        if phone.startswith('+44'):  # UK - not allow international long code -> use Alphanumeric Sender IDs
            from_ = settings.SMS_ALPHANUMERIC_SENDER_IDS
        message = client.messages.create(
            body=message,
            from_=from_,
            to=phone
        )
        logger.info(f'twilio {message.__dict__}')
        return message.status == 'queued'

    @staticmethod
    def sns(phone, message):
        _ = client.publish(
            PhoneNumber=phone,
            Message=message,
            MessageAttributes={
                'AWS.SNS.SMS.SenderID': {
                    'DataType': 'String',
                    'StringValue': settings.SMS_ALPHANUMERIC_SENDER_IDS
                },
                'AWS.SNS.SMS.SMSType': {
                    'DataType': 'String',
                    'StringValue': 'Transactional'
                }
            }
        )
        logger.info(f'sns {_}')
        return _.get('ResponseMetadata', {}).get('HTTPStatusCode') == 200

    @staticmethod
    def backup(phone, message):
        if not SMS.sms_to(phone, message):
            logger.error(f"SMS.to send sms fail: phone {phone} message {message}")
            if not SMS.sns(phone, message):
                logger.error(f"SNS send sms fail: phone {phone} message {message}")
                return False
        return True

    @staticmethod
    def send_sms(phone, message):
        # info: https://docs.aws.amazon.com/sns/latest/api/API_Publish.html
        # Phone number in E.164 format
        try:
            if phone.startswith('+84'):
                _ = FPT.send_sms(phone[1:], message)
                logger.info(f"FPT send sms: phone {phone} message {message} {_}")
                return _.status_code == 200
            else:
                # if not SMS.twilio(phone, message):
                #     logger.error(f"Twilio send sms fail: phone {phone} message {message}")
                #     return SMS.backup(phone, message)
                # return True
                logger.info(f"SMS.backup send sms: phone {phone} message {message}")
                return SMS.backup(phone, message)
        except TwilioRestException:
            logger.exception(f'Twilio send sms error : phone {phone} message {message}')
            return SMS.backup(phone, message)
        except:
            logger.exception(f'First sms solution error : phone {phone} message {message}')
            return SMS.backup(phone, message)
