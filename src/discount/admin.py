from django.contrib import admin
from .models import DiscountCode


class MyAdmin(admin.ModelAdmin):
    list_display = ('id', 'code', 'applied', 'expire',
                    'prefix', 'lead_source', 'currency',
                    'allow_methods', 'not_allow_methods')


admin.site.register(DiscountCode, MyAdmin)
