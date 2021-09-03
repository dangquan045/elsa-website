from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass
    def test(self):
        data = 'BODY data notify_xendit'
        info = 'POST data check_discount_xendit'
        session = '__'.join([
            data['id'],
            info['membership'], info['phone'], info['email'], info['discount_code'],
            '', 'LEAD',
            info['name'], info['lead_source']
        ])

    def full_flow(self):
        from xendit import Xendit

        api_key = settings.XENDIT_API_KEY
        xendit_instance = Xendit(api_key=api_key)
        DirectDebit = xendit_instance.DirectDebit
        # customer = DirectDebit.create_customer(
        #     reference_id="merc-1594279037",
        #     email="test.email@xendit.co",
        #     given_names="Hung Vu",
        # )
        # print(customer)
        # card_linking = DirectDebit.helper_create_card_link(
        #     account_mobile_number="+62818555988",
        #     card_last_four="8888",
        #     card_expiry="06/24",
        #     account_email="test.email@xendit.co",
        # )
        # linked_account = DirectDebit.initialize_tokenization(
        #     customer_id=customer.id,
        #     channel_code="DC_BRI",
        #     properties=card_linking,
        # )
        # print(linked_account)
        linked_account = DirectDebit.validate_token_otp(
            linked_account_token_id="lat-1208d874-8d36-4e89-bd87-5d5dae2e65c5",
            otp_code="333000",
        )
        print(linked_account)

    def handle(self, *args, **options):
        self.test()