from django.db import models
from django.contrib.postgres.fields import JSONField
from django.conf import settings
from django.utils import timezone


def no_expired():
    if settings.USE_TZ:
        # timeit shows that datetime.now(tz=utc) is 24% slower
        return timezone.datetime(year=3000, month=1, day=1, tzinfo=timezone.utc)
    else:
        return timezone.datetime(year=3000, month=1, day=1)


class BasicProductType(models.Model):
    ELSA_ACTIVATION_CODE = "elsa_activation_code"
    YOLA_ACTIVATION_CODE = "yola_activation_code"
    CHOICES = [
        (ELSA_ACTIVATION_CODE, ELSA_ACTIVATION_CODE),
        (YOLA_ACTIVATION_CODE, YOLA_ACTIVATION_CODE)
    ]
    ProductType = models.CharField(choices=CHOICES, max_length=50, default=ELSA_ACTIVATION_CODE)


class BasicProduct(models.Model):
    product_code = models.CharField(max_length=50, unique=True)
    product_name = models.CharField(max_length=250)
    product_type = models.CharField(choices=BasicProductType.CHOICES, max_length=50,
                                    default=BasicProductType.ELSA_ACTIVATION_CODE)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)


class Combo(models.Model):
    combo_name = models.CharField(max_length=250, unique=True)
    data = JSONField(null=True)

    active = models.IntegerField(default=1, null=True)
    effective = models.DateTimeField(default=timezone.now)
    expire = models.DateTimeField(default=no_expired)

    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def _get_one(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            return None

    @classmethod
    def get_combo_by_id(cls, combo_id):
        return cls._get_one(id=combo_id)

    def get_total_info(self):
        _ = self.data
        order_description = ' and '.join(
            [f'{_[name]["quantity"]} x {name}' for name in _ if _[name]])
        amount_order = sum( [_[name]["quantity"] * _[name]["price"] for name in _ if _[name]])
        return order_description, amount_order
