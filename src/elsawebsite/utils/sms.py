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
logger = logging.getLogger('logdna')

class SMS:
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
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer srzQWvO4VGcQsf6NlM0YgEiCP9aB3D6g'
        }
        res = requests.post("https://api.sms.to/sms/send", json=payload, headers=headers)
        logger.info(f'sms.to {res.text}')
        data = res.json()
        return data['success']

    @staticmethod
    def twilio(phone, message):
        account_sid = 'AC5929e5b65448012faf5880c20ed6c4de'
        auth_token = 'a760460be10bf0c4cbb0cb94916a10c0'
        client = Client(account_sid, auth_token)

        message = client.messages.create(
            body=message,
            from_='+19099134771',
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
                    'StringValue': "ELSA"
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
    def send_sms(phone, message):
        # info: https://docs.aws.amazon.com/sns/latest/api/API_Publish.html
        # Phone number in E.164 format
        try:
            if phone.startswith('+84'):
                _ = FPT.send_sms(phone[1:], message)
                return _.status_code == 200
            else:
                if not SMS.twilio(phone, message):
                    logger.error(f"Twilio send sms error: phone {phone} message {message}")
                    if not SMS.sms_to(phone, message):
                        logger.error(f"SMS.to send sms error: phone {phone} message {message}")
                        if not SMS.sns(phone, message):
                            logger.error(f"SNS send sms error: phone {phone} message {message}")
                            return False
                return True
        # except TwilioRestException:
        #     SMS.sms_to(phone, message)
        except Exception as e:
            logger.exception(f'First sms solution fail : phone {phone} message {message}')
            if not SMS.sms_to(phone, message):
                logger.error(f"SMS.to send sms error: phone {phone} message {message}")
                if not SMS.sns(phone, message):
                    logger.error(f"SNS send sms error: phone {phone} message {message}")
                    raise e
