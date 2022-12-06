import json
from datetime import timedelta
from django.utils import timezone
from django.db import models
from django.contrib.postgres.fields import JSONField


class Token(models.Model):

	access_token = models.CharField(max_length=200)
	created = models.DateTimeField(auto_now_add=True)
	updated = models.DateTimeField(auto_now=True)

	def __str__(self):
		return self.access_token

	def is_expired(self):
		remain = (timezone.now() - self.updated).total_seconds()
		print(f'check if token is_expired updated: {self.updated} now: {timezone.now()} total second remain {remain}')
		expiry = timedelta(seconds=30 * 60).total_seconds()  # using 45 minute to avoid token expired at 59th minute
		return remain >= expiry


class LeadsAbstract(models.Model):
	membership = models.CharField(max_length=300)
	name = models.CharField(max_length=30)
	email = models.CharField(max_length=50)
	phone = models.CharField(max_length=11)
	lead_source = models.CharField(max_length=30)
	address = models.CharField(max_length=100)
	CRMID = models.CharField(max_length=100)
	deal_id = models.CharField(max_length=100, blank=True, null=True)
	utm_source = models.CharField(max_length=100, null=True)
	utm_campaign = models.CharField(max_length=100, null=True)
	utm_term = models.CharField(max_length=100, null=True)
	utm_content = models.CharField(max_length=100, null=True)
	facebook_adset = models.CharField(max_length=100, null=True)
	discount_code = models.CharField(max_length=100, null=True)
	created = models.DateTimeField(auto_now_add=True)
	extra_col = models.CharField(max_length=300, null=True)
	data = JSONField(null=True, blank=True)

	class Meta:
		abstract = True

	def __str__(self):
		return self.email

	@classmethod
	def get_by_email(cls, email):
		try:
			_ = cls.objects.filter(email=email).latest('created')
			return {
				'Phone': _.phone,
				'Email': _.email,
				'Full_Name': _.name,
				'CRMID': _.CRMID
			}
		except:
			return None

	@classmethod
	def get_by_phone(cls, phone):
		try:
			_ = cls.objects.filter(phone=phone).latest('created')
			return {
				'Phone': _.phone,
				'Email': _.email,
				'Full_Name': _.name,
				'CRMID': _.CRMID
			}
		except:
			return None

	@classmethod
	def get(cls, crmid):
		try:
			_ = cls.objects.filter(CRMID=crmid).latest('created')
			# extra = json.loads(_.extra_col)
			extra = _.data or json.loads(_.extra_col)
			return {
				'Phone': _.phone,
				'Email': _.email,
				'Full_Name': _.name,
				'data': _.data,
				'Discount_Code_Selling_Price': extra.get('Discount_Code_Selling_Price'),
				'Amount': extra.get('Amount'),
				'Package': extra.get('Package'),
				'quantity_package': extra.get('quantity_package'),
				'user_ip': extra.get('user_ip', ''),
				'query_dict': extra.get('query_dict', {}),
				'cookie': extra.get('cookie', {}),
			}
		except:
			return {}


class Leads(LeadsAbstract):
	class Meta:
		indexes = [
			models.Index(fields=['phone'], name='lead_phone_idx'),
			models.Index(fields=['CRMID'], name='lead_crmid_idx'),
		]


class LeadsHistory(LeadsAbstract):
	class Meta:
		pass


# leads Fake when call CRM fail
# TODO: using it to save all submitted data even if call CRM successful
class LeadsFakeAbstract(models.Model):
	membership = models.CharField(max_length=300)
	name = models.CharField(max_length=30)
	email = models.CharField(max_length=50)
	phone = models.CharField(max_length=11)
	lead_source = models.CharField(max_length=30)
	address = models.CharField(max_length=100)
	crmid_fake = models.CharField(max_length=100, null=True)
	deal_id = models.CharField(max_length=100, blank=True, null=True)
	utm_source = models.CharField(max_length=100, null=True)
	utm_campaign = models.CharField(max_length=100, null=True)
	utm_term = models.CharField(max_length=100, null=True)
	utm_content = models.CharField(max_length=100, null=True)
	facebook_adset = models.CharField(max_length=100, null=True)
	discount_code = models.CharField(max_length=20, null=True)
	created = models.DateTimeField(auto_now_add=True)
	extra_col = models.CharField(max_length=300, null=True)
	extra_crmid = models.TextField(null=True)
	flag = models.BooleanField(default=False, null=True, blank=True)
	data = JSONField(null=True, blank=True)

	class Meta:
		abstract = True

	def __str__(self):
		return self.email

	@classmethod
	def get_by_email(cls, email):
		try:
			_ = cls.objects.filter(email=email).latest('created')
			# extra = json.loads(_.extra_col)
			extra = _.data or json.loads(_.extra_col)
			return {
				'Phone': _.phone,
				'Email': _.email,
				'Full_Name': _.name,
				'Discount_Code_Selling_Price': extra.get('Discount_Code_Selling_Price'),
				'Amount': extra.get('Amount'),
				'crmid_fake': _.crmid_fake,
			}
		except:
			return None

	@classmethod
	def get(cls, crmid_fake):
		try:
			_ = cls.objects.filter(crmid_fake=crmid_fake).latest('created')
			# extra = json.loads(_.extra_col)
			extra = _.data or json.loads(_.extra_col)
			return {
				'Phone': _.phone,
				'Email': _.email,
				'Full_Name': _.name,
				'data': _.data,
				'Discount_Code_Selling_Price': extra.get('Discount_Code_Selling_Price'),
				'Amount': extra.get('Amount'),
				'Package': extra.get('Package'),
				'quantity_package': extra.get('quantity_package'),
				'user_ip': extra.get('user_ip', ''),
				'query_dict': extra.get('query_dict', {}),
				'cookie': extra.get('cookie', {}),
			}
		except:
			return {}


class LeadsFake(LeadsFakeAbstract):
	class Meta:
		pass
		# indexes = [
		# 	models.Index(fields=['email'], name='lead_fake_email_idx'),
		# 	models.Index(fields=['crmid_fake'], name='lead_crmid_fake_idx'),
		# ]


class LeadsFakeHistory(LeadsFakeAbstract):
	class Meta:
		pass


class LeadsGlobalAbstract(models.Model):
	crm_id = models.CharField(max_length=300, unique=True, null=True)
	membership = models.CharField(max_length=300, null=True)
	name = models.CharField(max_length=30, null=True)
	email = models.CharField(max_length=50)
	phone = models.CharField(max_length=11, null=True)
	lead_source = models.CharField(max_length=30)
	country = models.CharField(max_length=5, null=True)
	discount_code = models.CharField(max_length=20, null=True)
	search = models.CharField(max_length=300, null=True)
	data = JSONField(null=True, blank=True)
	gclid_field = models.CharField(max_length=50, null=True)
	voucher = models.CharField(max_length=30, null=True)
	paypal_tx = models.CharField(max_length=30, null=True)
	paypal_data = JSONField(null=True, blank=True)
	list_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
	discount_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
	discount_second_code = models.CharField(max_length=30, null=True)
	created = models.DateTimeField(auto_now_add=True)
	updated = models.DateTimeField(auto_now=True)

	class Meta:
		abstract = True

	def __str__(self):
		return self.email


class LeadsGlobal(LeadsGlobalAbstract):
	class Meta:
		pass
		# indexes = [
		# 	models.Index(fields=['crm_id'], name='lead_global_crm_id_idx'),
		# ]


class LeadsGlobalHistory(LeadsGlobalAbstract):
	class Meta:
		pass
