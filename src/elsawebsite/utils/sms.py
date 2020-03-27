import boto3
from django.conf import settings
from elsawebsite.utils import FPT

client = boto3.client(
    "sns", region_name="us-east-1",
     aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
)


class SMS:
    @staticmethod
    def check_format_e164(phone):
        'regex = /^\+(?:[0-9] ?){6,14}[0-9]$/;'
        return phone

    @staticmethod
    def send_sms(phone, message):
        # info: https://docs.aws.amazon.com/sns/latest/api/API_Publish.html
        # Phone number in E.164 format
        try:
            if phone.startswith('+84'):
                _ = FPT.send_sms(phone[1:], message)
                return _.status_code == 200
            else:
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
                return _.get('ResponseMetadata', {}).get('HTTPStatusCode') == 200
        except:
            raise
