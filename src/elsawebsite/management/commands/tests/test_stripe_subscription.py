from django.core.management.base import BaseCommand

from elsawebsite.payment_views import StripeSubNotify


class Command(BaseCommand):
    help = 'stripe-subscription'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_success_payment_stripe_sub():
        order_no = 'stripe_subNONZOHO-03be3d02-d1f5-4209-bddb-fe6272bac716'
        crm_id = 'NONZOHO-58686c26-57d8-4c80-90ed-854c204207d1'
        data_type = 'LEAD'
        customer_name = ''
        country_code = ''
        customer_email = 'quyen+270622@elsanow.io'
        phone = ''
        lead_source = 'Affiliate'
        discount_code = 'CODETEST'
        price_reducing_code = ''
        membership = 'one_year_credit'
        quantity = 1
        amount = 56.24
        currency = 'usd'
        device = ''
        method = 'stripe'
        payment_info = StripeSubNotify()._tweak.get_user_info(order_no)
        print(StripeSubNotify().success_payment_stripe_sub(order_no,
                                                           crm_id,
                                                           data_type,
                                                           customer_name,
                                                           country_code,
                                                           customer_email,
                                                           phone,
                                                           lead_source,
                                                           discount_code,
                                                           price_reducing_code,
                                                           membership,
                                                           quantity,
                                                           amount,
                                                           currency.lower(),
                                                           device,
                                                           method,
                                                           payment_info))

    def handle(self, *args, **options):
        self.test_success_payment_stripe_sub()
