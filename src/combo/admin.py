from django.contrib import admin
from .models import BasicProduct


class BasicProductAdmin(admin.ModelAdmin):
    list_display = ('product_code', 'product_name', 'product_type', 'updated')
    search_fields = ('product_code', )


admin.site.register(BasicProduct, BasicProductAdmin)