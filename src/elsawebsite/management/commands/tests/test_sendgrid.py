from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone
from sendgrid.helpers.mail import *
from elsawebsite.baseviews import BaseView, BasePaymentView


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def see_body(self):
        import sendgrid
        import os

        sg = sendgrid.SendGridAPIClient(api_key=os.environ.get('SENDGRID_API_KEY'))
        from_email = Email("test@example.com")
        to_email = To("test@example.com")
        subject = "Sending with SendGrid is Fun"
        content = Content("text/plain", "and easy to do anywhere, even with Python")
        content2 = Content("text/html", "and easy to do anywhere, even with Python")
        mail = Mail(from_email, to_email, subject, content)
        mail.add_content(content2)
        request_body=mail.get()
        print(request_body)

    def handle(self, *args, **options):
        # BasePaymentView().send_email('Hung', 'viethungttbk@gmail.com', ['test'], 'TEST', 'VN')
        self.see_body()
