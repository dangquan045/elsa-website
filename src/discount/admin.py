from django.contrib import admin
from .models import DiscountCode


class MyAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'applied', 'expire')


admin.site.register(DiscountCode, MyAdmin)
