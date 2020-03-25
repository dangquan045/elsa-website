import boto3

client = boto3.client( "sns", region_name="ap-southeast-1")


class SMS:
    @staticmethod
    def formant_e164(phone):
        return phone

    @staticmethod
    def send_sms(phone, message):
        # info: https://docs.aws.amazon.com/sns/latest/api/API_Publish.html
        # Phone number in E.164 format
        client.publish(
            PhoneNumber=SMS.formant_e164(phone),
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
