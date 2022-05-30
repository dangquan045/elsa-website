import json

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from api.models_campaign import CampaignK12Registration, CampaignK12EntryIDs
from elsawebsite.utils import zoho
import unittest


# Write your test case here
class Test(unittest.TestCase):
    def test_get_membership(self):
        deal_id = '3360854000152475270'
        deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        # membership = zoho.package_sold_to_membership(package_sold, allow_multiple_package=False)
        membership = zoho.get_membership(deal_info)
        print(membership)
        self.assertEqual(membership, 'lifetime_membsership')


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_get_():
        OAUTH_TOKEN = zoho.get_zoho_token()
        print(OAUTH_TOKEN)
        lead_info = zoho.get_lead_by_lead_id('3360854000159361342', OAUTH_TOKEN)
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

    @staticmethod
    def generate_code(lead_id, deal_email, deal_name):
        lead_info = zoho.get_lead_by_lead_id(lead_id)
        if lead_info:
            try:
                json_data = json.loads(lead_info)["data"][0]
                invite_id = json_data.get('invite_id')
                print(invite_id)
                if invite_id:
                    referral_data = CampaignK12Registration.get_by_invite_id(invite_id)
                    print(referral_data)
                    if referral_data:
                        lottery = CampaignK12EntryIDs.get_or_create(deal_email=deal_email, deal_name=deal_name, camp_email_reg=referral_data)
                        print(lottery)
                        referral_data.referrals_count = referral_data.referrals_count + 1
                        referral_data.save()
            except Exception as e:
                print(str(e))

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
        # data = zoho.get_amount_from_deal('3360854000144414443')
        # print(data)
        # code, amount, name, email, phone, membership, crm_id, stage, discount_code = data
        # print(self.break_memberships(membership))

        # tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        # unittest.TextTestRunner(verbosity=2).run(tests)
        # pass

        # deal_id = '3360854000169660004'
        # deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        # lead_source, amount, currency, _vl, lead_id, discount_code = zoho.extract_deal_info_for_tracking(deal_info)
        # print(lead_source, amount, currency, _vl, lead_id, discount_code)

        lead_id = '3360854000200405918'
        deal_email = 'quyen@elsanow.io'
        deal_name = 'Test 2605'

        self.generate_code(lead_id=lead_id, deal_email=deal_email, deal_name=deal_name)
