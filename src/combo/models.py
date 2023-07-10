from django.db import models
from django.contrib.postgres.fields import JSONField
from django.conf import settings
from django.utils import timezone

from elsawebsite.discount_plan import DiscountSecond
from elsawebsite.utils.s3 import Converter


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
    combo_prefix = models.CharField(max_length=20, null=True, blank=True, default='TELVI')
    combo_currency = models.CharField(max_length=20, null=True, blank=True, default='vnd')
    allow_discount = models.IntegerField(default=0, null=True, blank=True)
    data = JSONField(null=True)
    # Data example
    # {"one_year_credit": {"name": "Khóa học nói tiếng Anh ELSA 1 năm", "price": 0, "quantity": 1,
    #                      "product_type": "elsa_activation_code", "discount_percent": 0},
    #  "lifetime_membership": {"name": "Khóa học nói tiếng Anh ELSA không giới hạn", "price": 1995000, "quantity": 1,
    #                          "product_type": "elsa_activation_code", "discount_percent": 0}}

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

    @classmethod
    def get_combo_by_ids(cls, ids):
        return cls.objects.filter(id__in=ids)

    def get_total_info(self):
        _ = self.data
        order_description = ' and '.join(
            [f'{_[name]["quantity"]} x {_[name].get("name") or name}' for name in _ if _[name]])
        amount_order = sum([_[name]["quantity"] * _[name]["price"] for name in _ if _[name]])
        return order_description, amount_order

    def get_multiple_membership(self):
        _ = self.data
        return ' and '.join(
            [f'{_[name]["quantity"]} x {name}' for name in _ if _[name]])

    def get_amount_dict(self):
        _ = self.data
        return {
            name: _[name]["quantity"] * _[name]["price"] for name in _ if _[name]
        }

    def get_amount_multi(self):
        _ = self.data
        memberships = {
            name: _[name]["quantity"] for name in _ if _[name]
        }
        result = {
            name: (
                _[name]["name"],
                _[name]["quantity"] * _[name]["price"]
            )
            for name in _ if _[name]
        }
        return memberships, result

    def get_amount_second_discount_multi(self, discount_second: DiscountSecond):
        _ = self.data
        memberships = {
            name: _[name]["quantity"] for name in _ if _[name]
        }
        result = {
            name: (
                _[name]["name"],
                _[name]["quantity"] * discount_second.price_combo(
                    self.combo_currency,
                    name,
                    _[name]["price"]
                )
            )
            for name in _ if _[name]
        }
        return memberships, result

    def get_base_amount(self):
        _ = self.data
        base_amount = sum(
            [_[name]["quantity"] * _[name]["price"] * 100 / (100 - float(_[name].get("discount_percent") or 0)) for name
             in _ if _[name]])
        return base_amount

    def get_combo_discount_total(self):
        _ = self.data
        amount_order = sum([_[name]["quantity"] * _[name]["price"] for name in _ if _[name]])
        base_amount = self.get_base_amount()
        return base_amount, 100 - round(amount_order * 100 / base_amount)

    def get_dict_info(self):
        order_description, amount_order = self.get_total_info()
        base_amount_order, discount_percent = self.get_combo_discount_total()
        return {
            'currency': self.combo_currency,
            'membership': self.get_multiple_membership(),
            'order_description': order_description,
            'base_price': base_amount_order,
            'discount_percent': discount_percent,
            'discount_price': amount_order,
            'order_description_short': order_description,
            'usd': Converter.convert_to_usd(amount_order, self.combo_currency),
            'base_usd': Converter.convert_to_usd(base_amount_order, self.combo_currency),
        }