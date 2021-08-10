from django.conf import settings
from django.contrib import admin

# Register your models here.
from django.utils.html import format_html

from .models import Influencer


class MyAdmin(admin.ModelAdmin):
    list_display = ('influencer_id', 'link', 'country', 'influencer_name',
                    'discount_code', 'default_discount_code', 'template',
                    'paypal_id', 'gsheet', 'active', 'updated')
    search_fields = ('influencer_id', 'discount_code', 'template')

    def link(self, obj):
        return format_html('<a href="{}/inf/{}/">View</a>',
                           settings.DOMAIN,
                           obj.influencer_id)

    def gsheet(self, obj):
        return format_html('<a href="https://docs.google.com/spreadsheets/d/{}/">View</a>',
                           obj.gsheet_id) if obj.gsheet_id != 'need_updating' else obj.gsheet_id

    link.short_description = 'LINK'
    gsheet.short_description = 'GSHEET'

admin.site.register(Influencer, MyAdmin)
# admin.site.register(MembershipPrice)
