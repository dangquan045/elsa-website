import datetime
import json
import time

import requests
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from api.models import Gsheet
from discount.models import DiscountCodeRestriction
from elsawebsite.baseviews import MultiMembership
from elsawebsite.utils.gsheet import post_to_rev_tracking_paypal, GsheetWriter, is_exist, open_sheet_by_key
from influencers.models import Influencer


class Command(BaseCommand):
    help = 'Test gsheet function'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def test_post_to_rev_tracking_paypal():
        args = ('77556530X4211025X', -20, ['APPEN01CIWFDA'],
                    'fordmarcos@gmail.com', 'APPEN01', 'one_year_credit', 35.99)
        kwargs = {'formatted_date': '2019-12-20', 'device': '!iPhone'}
        post_to_rev_tracking_paypal(*args, **kwargs)

    @staticmethod
    def test_cron_job():
        rows = Gsheet.get_fail_cases()
        for row in rows:
            print(row)
            func = getattr(GsheetWriter, row.function)
            func(*json.loads(row.args), **json.loads(row.kwargs))
            row.flag = True
            row.save()
            try:
                time.sleep(1)
                pass
            except:
                pass

    @staticmethod
    def check_restriction(restriction, data):
        """
        Check if data pass the retriction
        :param restriction: restriction model's object
        :param data: post data
        :return: is_pass <boolean>, reason <string>
        """
        allow = restriction.allow
        if 'email' in allow:
            if 'email' not in data:
                return False, 'Missing email'
            gsheet_urls = allow['email']
            for gsheet_url in gsheet_urls:
                if is_exist(data['email'], gsheet_url):
                    return True, ''
        return False, allow.get('message', 'Your email is not valid')

    @staticmethod
    def test_influencer():
        membership, voucher_list, customer_email, discount_code, amt, discount_percent = ('one_year_credit', ['APPEN01CIWFDA'],
         'fordmarcos@gmail.com', 'APPEN01', 35.99, 20)
        formatted_date = '2019-12-20'
        method = 'paypal'
        price_reducing_code = ''
        package_dict = {}
        lead_source = 'xxx'
        if package_dict is None:
            package_dict = {}
        month = str(datetime.datetime.now().month)
        year = str(datetime.datetime.now().year)
        if formatted_date:
            _ = formatted_date.split("-")
            if len(_) > 2:
                year = _[0]
                month = _[1]

        def write_to_gsheet(_gsheet_id):

            _sheet_ = open_sheet_by_key(_gsheet_id, worksheet=0)

            _note_ = ""

            _rev_share_ = _sheet_.cell(2, 10, value_render_option='FORMULA').value

            if len(package_dict) > 0:

                for _package_ in package_dict:
                    _voucher_ = ', '.join(package_dict[_package_]['vouchers'])

                    _membership_ = _package_

                    _amt_ = package_dict[_package_]['amount']

                    _row_ = [_membership_, _voucher_, customer_email, formatted_date, month, discount_percent,

                             _amt_, year, _note_, _rev_share_, method, price_reducing_code, lead_source]

                    _sheet_.insert_row(_row_, index=2, value_input_option="USER_ENTERED")

            else:

                _voucher_ = ', '.join(voucher_list)

                _row_ = [membership, _voucher_, customer_email, formatted_date, month, discount_percent,

                         amt, year, _note_, _rev_share_, method, price_reducing_code, lead_source]

                _sheet_.insert_row(_row_, index=2, value_input_option="USER_ENTERED")

        write_to_gsheet('1AlYd95NCgVRQw3PHDzE3ixmdJsm8AJWA_qp2IZCQt-o')

    def handle(self, *args, **options):
        """
        Only test on dev or staging
        """
        if settings.ENVIRON == 'PROD':
            print('Please test on staging environment')
            return

        # self.test_post_to_rev_tracking_paypal()
        # self.test_cron_job()
        # res = requests.get('http://0.0.0.0:5000/api/cron-gsheet')
        # print(res.text)

        # influencer = Influencer.objects.filter(discount_code__contains='INFRACHELJAV')[0]
        # print(influencer.gsheet_id)
        # print(is_exist('hung@idp.com', 'https://docs.google.com/spreadsheets/d/15lbxzSBBB1ryWEFVoJnN1ZkkFWUn1fx1FV9mwsCbgN4/edit#gid=0'))
        # data = {
        #     'email': 'camvan.nguyen@idp.com',
        #     'voucher': 'TEST'
        # }
        # restriction = DiscountCodeRestriction.get(data['voucher'])
        # if restriction:
        #     is_pass, reason = self.check_restriction(restriction, data)
        #     print(is_pass, reason)
        # self.test_influencer()
        multi_membership = MultiMembership()
        package_dict = multi_membership.get_package_dict('lifetime_membership', 'TELVI', 'vnd', 'COVID50', None)
        print(package_dict)
