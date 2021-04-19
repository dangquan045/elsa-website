from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from instamojo_wrapper import Instamojo



class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        api = Instamojo(api_key=settings.MOJO_API_KEY,
                        auth_token=settings.MOJO_AUTH_TOKEN,
                        endpoint='https://test.instamojo.com/api/1.1/')
        response = api.payment_request_create(
            amount='3499',
            purpose='FIFA 16',
            send_email=True,
            email="foo@example.com",
            redirect_url="http://web-stag.elsanow.co/",
            webhook="http://web-stag.elsanow.co/payment/notify_adyen",
            allow_repeated_payments=False
        )
        print(response)
        # print the long URL of the payment request.
        print(response['payment_request']['longurl'])
        # print the unique ID(or payment request ID)
        print(response['payment_request']['id'])

        # https://web-stag.elsanow.co/en/?payment_id=MOJO1414R05A21836945&payment_status=Credit&payment_request_id=a933876b29da425797ce831f7919657d
        # response = api.payment_request_status('a933876b29da425797ce831f7919657d')
        # print(response)
        pass
