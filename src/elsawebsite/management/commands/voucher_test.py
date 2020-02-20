from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.zoho import *
from helper import profile as pf
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from discount.models import DiscountCode

class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass
    @staticmethod
    def get_base_amount(membership, *args, **kwargs):
        # return BaseView.get_amount(membership)
        amount_order = '1995000'
        order_description = 'Khóa học nói tiếng Anh ELSA Speak không giới hạn'
        if membership == 'one_year_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 năm'
            amount_order = '895000'
        if membership == 'six_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 6 tháng'
            amount_order = '489000'
        if membership == 'three_months_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 3 tháng'
            amount_order = '289000'
        if membership == 'one_month_credit':
            order_description = 'Khóa học nói tiếng Anh ELSA Speak 1 tháng'
            amount_order = '99000'
        return order_description, amount_order
    def break_memberships(self, membership):
        _memberships = membership.split(' and ')
        memberships = {}
        for _ in _memberships:
            info = _.split(' x ')
            number, name = info if len(info) > 1 else (1, info[0])
            memberships[name] = int(number)
        return memberships
    def handle(self, *args, **options):
        membership = 'lifetime_membership'
        quantity = 1
        discount_percent = ""
        discount_code = ""
        price_reducing_code = "LOUIS_1"
        voucher_list = {}
        code = None
        if price_reducing_code:
            code = DiscountCode.get(code=price_reducing_code)
        memberships = self.break_memberships(membership)
        for name in memberships:
            order_description, vn_amount_order = self.get_base_amount(name)
            if code != None:
                vn_amount_order = str(round(code.apply_discount(float(vn_amount_order), name)[name]))
            #usd_amount_order = self.convert_vnd_to_usd(vn_amount_order)
            #voucher_list.update(voucher_util.gen_voucher_list(name, memberships[name],
                                                              #discount_percent, discount_code, usd_amount_order))
            print(vn_amount_order)
        return voucher_list