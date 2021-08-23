from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from elsawebsite.utils import zoho


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_get_():
        OAUTH_TOKEN = zoho.get_zoho_token()
        print(OAUTH_TOKEN)
        lead_info = zoho.get_lead_by_lead_id('3360854000067607825', OAUTH_TOKEN)
        print(lead_info)

    @staticmethod
    def test_token():
        print(zoho.get_zoho_token())

    @staticmethod
    def test_crm_get_client_info():
        record_id = '3360854000068071293'
        # print(zoho.get_client_info(record_id))
        x = zoho.get_deal_from_deal_zoho(record_id)
        print(x['Code'])
        print("x['Code'] is None", x['Code'] is None)
        print("x['Code'] = None", x['Code'] == 'None')
        # print("x['Discount_Code'] is None", x['Discount_Code'] is None)
        # print("x['Discount_Code'] = None", x['Discount_Code'] == 'None')
        # print("x['Discount_Code'] = Null", x['Discount_Code'] == 'null')
        # print(zoho.get_data_from_deal(record_id))
        # print(zoho.get_data_from_deal_v0(record_id))

    @staticmethod
    def break_memberships(membership):
        _memberships = membership.split(' and ')
        memberships = {}
        for _ in _memberships:
            info = _.split(' x ')
            number, name = info if len(info) > 1 else (1, info[0])
            memberships[name] = int(number)
        return memberships

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        # if settings.ENVIRON == 'PROD':
        #     print('Please test on staging environment')
        #     return

        # self.test_crm_get_client_info()
        # self.test_get_()
        # print(zoho.get_deal_from_deal_zoho('3360854000084868557'))
        # print(zoho.get_client_info('3360854000084868557'))
        # print(zoho.convert_lead_to_deal('3360854000091920665',payment_method='test', amount=0, deal_name='HUng test',
        #                                 voucher_list=['']))
        data = zoho.get_amount_from_deal('3360854000144414443')
        print(data)
        code, amount, name, email, phone, membership, crm_id, stage, discount_code = data
        print(self.break_memberships(membership))