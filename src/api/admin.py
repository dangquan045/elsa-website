from django.contrib import admin

# Register your models here.

from .models_api_client import APIClient


class APIClientAdmin(admin.ModelAdmin):
    list_display = ('client_id', 'licences', 'used_licences')
    search_fields = ('client_id',)


admin.site.register(APIClient, APIClientAdmin)
