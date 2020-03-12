from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.fpt import cal_fpt_sms_api
from elsawebsite.utils.zoho import get_data_from_deal


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        deal_id = '3360854000058057052'
        fpt_api_url = 'api/v1/orders/create-order'
        name, email, phone, membership, crm_id, stage = get_data_from_deal('3360854000058057052')
        body = {"phone": phone, "payment_method": 'COD', "email": email, "name": name, "payment_status": 0,
                "delivery_status_code": 0, "product_code": membership, "deal_id": deal_id, "stage": stage}
        response = cal_fpt_sms_api(fpt_api_url, body)
        print(f'{response.text} {response.headers}')
        print(response.json()['data']['id'])
