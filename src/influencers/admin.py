from django.contrib import admin

# Register your models here.
from .models import Influencer, MembershipPrice

admin.site.register(Influencer)
admin.site.register(MembershipPrice)
