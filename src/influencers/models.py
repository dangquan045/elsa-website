from django.conf import settings
from django.db import models
from django.contrib.postgres.fields import JSONField
import datetime


# Create your models here.
from django.utils import timezone


def no_expired():
	if settings.USE_TZ:
		# timeit shows that datetime.now(tz=utc) is 24% slower
		return timezone.datetime(year=3000, month=1, day=1, tzinfo=timezone.utc)
	else:
		return timezone.datetime(year=3000, month=1, day=1)


class Influencer(models.Model):
    country = models.CharField(max_length=10, default='EN', null=True)
    influencer_id = models.CharField(max_length=100, primary_key=True)
    paypal_id = models.CharField(max_length=100, null=True)
    gsheet_id = models.CharField(max_length=200, null=True)
    default_discount_code = models.CharField(max_length=200)
    discount_code = models.CharField(max_length=300)
    influencer_name = models.CharField(max_length=100, null=True)
    template = models.CharField(max_length=200, default=None, null=True, blank=True)
    active = models.IntegerField(default=1, null=True, blank=True)
    extra_info = JSONField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    # For global influencers
    discount_code_map = JSONField(null=True, blank=True)
    template_map = JSONField(null=True, blank=True)
    promotion_map = JSONField(null=True, blank=True)
    lead_source = models.CharField(max_length=30, default=None, null=True, blank=True)
    media_source_app = models.CharField(max_length=100, default=None, null=True, blank=True)
    owner = models.CharField(max_length=200, default=None, null=True, blank=True)
    comission = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    start_date = models.DateTimeField(default=timezone.now)
    promotion = models.TextField(null=True, blank=True)
    inactive_redirect_link = models.CharField(max_length=300, null=True, blank=True)
    tracking_link = models.CharField(max_length=300, null=True, blank=True)
    banner_title = JSONField(null=True, blank=True)

    effective = models.DateTimeField(default=timezone.now)
    expire = models.DateTimeField(default=no_expired)


class MembershipPrice(models.Model):
	country = models.CharField(max_length=25)
	data = JSONField(null=True)
	one_month = models.DecimalField(max_digits=5, decimal_places=2)
	three_month = models.DecimalField(max_digits=5, decimal_places=2)
	six_months = models.DecimalField(max_digits=5, decimal_places=2)
	one_year = models.DecimalField(max_digits=5, decimal_places=2)
	lifetime = models.DecimalField(max_digits=5, decimal_places=2)
	created = models.DecimalField(max_digits=5, decimal_places=2)
	updated = models.DecimalField(max_digits=5, decimal_places=2)


# class GlobalInfluencer(models.Model):
# 	influencer_id = models.CharField(max_length=100, primary_key=True)
# 	default_prefix = models.CharField(max_length=5)
# 	default_template = models.CharField(max_length=200, default=None, null=True, blank=True)
# 	prefix_map = JSONField(null=True, blank=True)
# 	template_map = JSONField(null=True, blank=True)
# 	gsheet_id = models.CharField(max_length=200)
# 	influencer_name = models.CharField(max_length=100)
# 	active = models.IntegerField(default=1, null=True, blank=True)
# 	extra_info = JSONField(null=True, blank=True)
# 	created = models.DateTimeField(auto_now_add=True)
# 	updated = models.DateTimeField(auto_now=True)

class Partnership(models.Model):
	first_name = models.CharField(max_length=100, null=True)
	last_name = models.CharField(max_length=100, null=True)
	email = models.CharField(max_length=200, null=True, blank=True)
	phone = models.CharField(max_length=20, null=True, blank=True)
	company_name = models.CharField(max_length=256, null=True, blank=True)
	job_title = models.CharField(max_length=200, null=True)
	city = models.CharField(max_length=200, null=True, blank=True)
	country = models.CharField(max_length=128)
	detail_inquiry = models.TextField(null=True, blank=True)
	hubspot_resp = JSONField(null=True, blank=True)
	created = models.DateTimeField(auto_now_add=True)
	updated = models.DateTimeField(auto_now=True)


def set_current_month():
	today = datetime.datetime.today()
	return today.month


def set_current_year():
	today = datetime.datetime.today()
	return today.year



class PartnershipNew(models.Model):
	first_name = models.CharField(max_length=100, null=True)
	last_name = models.CharField(max_length=100, null=True)
	email = models.CharField(max_length=200, null=True, blank=True)
	contact = models.CharField(max_length=200, null=True, blank=True)
	contact_type = models.CharField(max_length=100, null=True, blank=True)
	company_name = models.CharField(max_length=256, null=True, blank=True)
	country = models.CharField(max_length=128)
	social_media_link = models.CharField(max_length=200, null=True, blank=True)
	website_link = models.CharField(max_length=200, null=True, blank=True)
	publisher_already = models.CharField(max_length=10, null=True, blank=True)
	how_you_promote = models.TextField(null=True, blank=True)
	why_elsa = models.TextField(null=True, blank=True)
	comments = models.TextField(null=True, blank=True)
	hubspot_resp = JSONField(null=True, blank=True)
	created = models.DateTimeField(auto_now_add=True)
	updated = models.DateTimeField(auto_now=True)


def set_current_month():
	today = datetime.datetime.today()
	return today.month


def set_current_year():
	today = datetime.datetime.today()
	return today.year




class Cost(models.Model):
	influencer_id = models.ForeignKey(
		Influencer,
		null=True,
		on_delete=models.CASCADE,
	)
	year = models.IntegerField(default=set_current_year)
	month = models.IntegerField(default=set_current_month)
	cost = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
	created = models.DateTimeField(auto_now_add=True)
	updated = models.DateTimeField(auto_now=True)

	