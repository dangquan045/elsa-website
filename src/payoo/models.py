from django.db import models, IntegrityError


class PayooOrder(models.Model):
    order_no = models.CharField(max_length=200, primary_key=True)
    session = models.CharField(max_length=500)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __repr__(self):
        return self.order_no

    @classmethod
    def get(cls, order_no):
        try:
            return cls.objects.get(order_no=order_no)
        except cls.DoesNotExist:
            return None

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            return cls.objects.update_or_create(defaults=kwargs, order_no=kwargs.get('order_no', ''))
        except IntegrityError:
            return None
