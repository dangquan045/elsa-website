from django.contrib import admin
from .models import DiscountCode, DiscountCodeRestriction


class DiscountCodeAdmin(admin.ModelAdmin):
    list_display = ('code', 'applied', 'expire',
                    'prefix', 'lead_source', 'currency',
                    'allow_methods', 'not_allow_methods')
    search_fields = ('code', 'prefix', 'lead_source')


class DiscountCodeRestrictionAdmin(admin.ModelAdmin):
    list_display = ('code', 'allow')
    search_fields = ('code',)


admin.site.register(DiscountCode, DiscountCodeAdmin)
admin.site.register(DiscountCodeRestriction, DiscountCodeRestrictionAdmin)
