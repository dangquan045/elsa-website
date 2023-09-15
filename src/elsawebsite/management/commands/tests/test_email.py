import datetime

from dateutil.relativedelta import relativedelta
from django.core.management.base import BaseCommand, CommandError
import logging
from django.conf import settings
from django.core.mail import EmailMultiAlternatives

from elsawebsite.payment.stripe_payment import StripeSubNotify
from elsawebsite.utils import gsheet, zoho, payment_portal, discount, interval
from django.template.loader import get_template
logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'
    email_template_folder = 'emails/payment-new'
    to_email = 'hung.vu@elsanow.io'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def conditions():
        """For email template"""
        return interval.conditions.generate_condition()

    @staticmethod
    def raffle(email):
        """For email template"""
        return interval.conditions.raffle(email)

    def send_email(self, name, to_email, voucher_list, discount_code, country, **kwargs):
        try:
            if country == 'VN':
                plaintext = get_template(f'{self.email_template_folder}/voucher-vn.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-vn.html')
            elif country == 'JP':
                plaintext = get_template(f'{self.email_template_folder}/voucher-jp.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-jp.html')
            else:
                plaintext = get_template(f'{self.email_template_folder}/voucher-en.txt')
                htmly = get_template(f'{self.email_template_folder}/voucher-en.html')
            d = {'name': name, 'voucher_list': voucher_list, 'discount_code': discount_code, 'customer_email': to_email,
                 **kwargs, **self.conditions(), **self.raffle(to_email)}
            print(d)
            subject, from_email = 'Welcome to ELSA Pro', settings.EMAIL_HOST_USER
            # to_list = ['vien@elsanow.io', to_email]
            to_list = [to_email, self.to_email]
            text_content = plaintext.render(d)
            html_content = htmly.render(d)
            msg = EmailMultiAlternatives(subject, text_content, from_email, to_list)
            msg.attach_alternative(html_content, "text/html")
            msg.send()
        except Exception as e:
            logger.exception("Send Email failed")

    def handle(self, *args, **options):
        # name = "Tran Phi Hong"
        # voucher_list = ["TELVIMOBGB79R (Khóa học nói tiếng Anh ELSA 6 tháng)"]
        # to_email = 'hung.vu@elsanow.io'
        # discount_code = "TELVI"
        # country = "VN"
        # try:
        #     self.send_email(name, to_email, voucher_list, discount_code, country)
        # except Exception as e:
        #     print('--e', str(e))
        x = StripeSubNotify()
        alternative_start_date = datetime.datetime.utcnow()
        alternative_next_billing_date = alternative_start_date + relativedelta(days=+7)
        x.send_email_sub_stripe('customer_name', 'viethungttbk@gmail.com', 'premium/en', 'subject',
                              **{'currency': 'usd',
                                 'product_type': 'premium',
                                 'next_bill_date': alternative_next_billing_date.strftime("%B %d, %Y"),
                                 'start_date': alternative_start_date.strftime("%B %d, %Y")})
