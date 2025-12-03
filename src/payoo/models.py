import logging

from django.db import models, IntegrityError
from django.contrib.postgres.fields import JSONField
logger = logging.getLogger(__name__)


class PaymentOrder(models.Model):
    order_no = models.CharField(max_length=200, primary_key=True)
    session = models.CharField(max_length=500)
    data = JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True

    @classmethod
    def get(cls, order_no):
        try:
            return cls.objects.get(order_no=order_no)
        except cls.DoesNotExist:
            logger.warning(f'[DoesNotExist] order no: {order_no} does not exist in table {cls.__name__}')
            return None

    @classmethod
    def get_orders(cls, crm_id):
        try:
            return cls.objects.filter(order_no__lte=f'{crm_id}z', order_no__gte=crm_id).order_by('-updated')
        except cls.DoesNotExist:
            logger.warning(f'[DoesNotExist] crm_id: {crm_id} does not exist in table {cls.__name__}')
            return None

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            return cls.objects.update_or_create(defaults=kwargs, order_no=kwargs.get('order_no', ''))
        except IntegrityError:
            logger.exception(f'[IntegrityError] update_or_create: {kwargs} to table {cls.__name__}')
            return None


class PayooOrder(PaymentOrder):
    pass


class PayooOrder2(PaymentOrder):
    pass


class MomoOrder(PaymentOrder):
    pass


class PaypalOrder(PaymentOrder):
    pass


class MojoOrder(PaymentOrder):
    pass


class XenditOrder(PaymentOrder):
    pass


class StripeSubOrder(PaymentOrder):
    pass


class StripeOnetimeOrder(PaymentOrder):
    pass


class ShopeeOrder(PaymentOrder):
    pass


class PaypalVietnamOrder(PaymentOrder):
    pass

class PaypalIndoOrder(PaymentOrder):
    pass


class PaypalTaiwanOrder(PaymentOrder):
    pass


class PaypalSeaOrder(PaymentOrder):
    pass

class PaypalHongkongOrder(PaymentOrder):
    pass

class PaypalJapanOrder(PaymentOrder):
    pass

class PaypalBrazilOrder(PaymentOrder):
    pass


class AfteeTaiwanOrder(PaymentOrder):
    pass


class PagSeguroOrder(PaymentOrder):
    pass


class My2P2CVietnamOrder(PaymentOrder):
    pass


class My2P2CIndoOrder(PaymentOrder):
    pass


class VietnamOrder(PaymentOrder):
    pass
