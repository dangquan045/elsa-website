from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone

from elsawebsite import utils


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def twilio(self):
        from twilio.rest import Client

        account_sid = 'AC6c27572e9806217192cae8be36235ea7'
        auth_token = '9649e9bf8af901b63dcd66fcea9b9060'
        client = Client(account_sid, auth_token)

        message = client.messages.create(
            body='Hi there!',
            from_='+84814538798',
            to='+84979511608'
        )

        print(message.sid)

    def sms(self):
        import requests
        # conn = http.client.HTTPSConnection("https://api.sms.to")
        payload = {
            "message": "Hi Sandra Wang, Louis testing sms, let me know it work",
            "to": "+62811910808",
            # "sender_id": "+84814538798",
        }
        headers = {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer Szln6YJ1c79GWcrYngstvXDlUiCluwaz'
        }
        res = requests.post("https://api.sms.to/sms/send", json=payload, headers=headers)
        data = res.text
        print(data)

    def handle(self, *args, **options):
        # print(utils.SMS.send_sms('+62811910808', 'ELSA verification code 123456'))
        # print(utils.FPT.send_sms('+91 9871456023', 'ELSA verification code 123456'))
        # self.twilio()
        self.sms()
