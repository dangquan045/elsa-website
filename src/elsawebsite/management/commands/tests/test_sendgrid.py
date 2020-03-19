from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta

from django.template.loader import get_template
from django.utils import timezone
from sendgrid.helpers.mail import *
from elsawebsite.baseviews import BaseView, BasePaymentView


class Command(BaseCommand):
    help = 'Test dhl'
    email_template_folder = 'emails'

    def add_arguments(self, parser):
        pass

    def see_html(self):
        plaintext = get_template(f'{self.email_template_folder}/voucher-vn.txt')
        htmly = get_template(f'{self.email_template_folder}/voucher-vn.html')
        d = {'name': 'name', 'voucher_list': ['voucher_list'], 'discount_code': 'discount_code', 'customer_email': to_email,
             }
        html_content = htmly.render(d)
        print(html_content)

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
        # self.see_body()
        self.see_html()
