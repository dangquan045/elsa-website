from django.test import TestCase
from discount.models import DiscountCode
from django.utils import timezone


class DiscountCodeTestCase(TestCase):
    def setUp(self):
        DiscountCode.objects.create(
            code="xxx", currency="vnd usd", prefix='all',
            one_month_percent=10
        )
        DiscountCode.objects.create(
            code="yyy", currency="vnd usd", prefix='all',
            one_month_percent=10,
            one_month_money=11,
            expire=timezone.now() + timezone.timedelta(days=1)
        )
        DiscountCode.objects.create(
            code="vvv", currency="vnd usd", prefix='all',
            expire=timezone.now() + timezone.timedelta(days=1)
        )
        DiscountCode.objects.create(
            code="zzz", currency="vnd usd", prefix='all',
            quantity=2, applied=1,
            expire=timezone.now() + timezone.timedelta(days=1)
        )

    def test_query(self):
        code = DiscountCode.get(code="xyz")
        assert code is None

    def test_is_valid_function(self):
        code = DiscountCode.get(code="xxx")
        code2 = DiscountCode.get(code="yyy")
        # assert not code.is_valid('', '')
        assert code2.is_valid('', 'vnd')
        # assert not code2.is_valid('', 'thb')

    def test_apply_discount_function(self):
        code = DiscountCode.get(code="xxx")
        code2 = DiscountCode.get(code="yyy")
        self.assertDictEqual(code.apply_discount(100, ['one_month_credit']), {'one_month_credit': 90})
        self.assertDictEqual(code2.apply_discount(100, ['one_month_credit']), {'one_month_credit': 89})

    def test_exception(self):
        code = DiscountCode.get(code="xxx")
        try:
            code.is_valid('', 'thb')
        except ValueError as e:
            assert str(e) == 'The discount code xxx not work for the currency thb'

    def test_quantity(self):
        code = DiscountCode.get('vvv')
        assert code.is_valid('', 'vnd')

        code.applying()
        assert code.applied == 1

        code = DiscountCode.count_apply('vvv')
        assert code.applied == 2

        code = DiscountCode.get('zzz')
        assert code.is_valid('', 'vnd')

        try:
            code.applying()
            code.is_valid('', 'vnd')
        except ValueError as e:
            assert str(e) == 'The discount code zzz is out of number'
