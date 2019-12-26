from django.test import TestCase
from .models import PayooOrder


class PayooOrderTestCase(TestCase):
    def setUp(self):
        PayooOrder.objects.create(
            order_no="xxx", session="test"
        )

    def test_query(self):
        code = PayooOrder.get(order_no="xyz")
        assert code is None
        code = PayooOrder.get(order_no="xxx")
        assert code.session == 'test'
