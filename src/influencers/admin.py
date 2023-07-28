from django.conf import settings
from django.contrib import admin

# Register your models here.
from django.utils.html import format_html

from .models import Influencer, Cost


class CostInline(admin.TabularInline):
    model = Cost


class MyAdmin(admin.ModelAdmin):
    list_display = ('influencer_id', 'link', 'country', 'influencer_name',
                    'discount_code', 'default_discount_code', 'template',
                    'paypal_id', 'gsheet', 'active', 'updated')
    search_fields = ('influencer_id', 'discount_code', 'template')
    inlines = [
        CostInline,
    ]

    def link(self, obj):
        return format_html('<a href="{}/inf/{}/">View</a>',
                           settings.DOMAIN,
                           obj.influencer_id)

    def gsheet(self, obj):
        gsheet_id = 'need_updating'
        if obj.gsheet_id != 'need_updating':
            tmp = (obj.gsheet_id or gsheet_id).split('/')
            gsheet_id = tmp[0]
            for s in tmp:
                if len(s) > len(gsheet_id):
                    gsheet_id = s
        return format_html('<a href="https://docs.google.com/spreadsheets/d/{}/">View</a>',
                           gsheet_id) if gsheet_id != 'need_updating' else gsheet_id

    link.short_description = 'LINK'
    gsheet.short_description = 'GSHEET'


class MyAdminCost(admin.ModelAdmin):
    list_display = ('influencer_id', 'year', 'month', 'cost', 'updated')
    search_fields = ['influencer_id']


admin.site.register(Influencer, MyAdmin)
admin.site.register(Cost, MyAdminCost)
# admin.site.register(MembershipPrice)
