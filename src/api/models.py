from django.db import models


class Raffle(models.Model):
	email = models.CharField(max_length=60)

	def __str__(self):
		return self.number

	@classmethod
	def get(cls, number):
		try:
			return cls.objects.get(id=number)
		except cls.DoesNotExist:
			return None

	@classmethod
	def new(cls, email):
		return cls.objects.create(email=email)


class CodID(models.Model):
	id = models.CharField(max_length=16, primary_key=True)
	voucher_code = models.CharField(max_length=24, null=True, blank=True)

	def __str__(self):
		if self.id:
			return self.id
		return None

	def get_voucher(self):
		if self.voucher_code:
			return self.voucher_code
		return None


class ChatFuelModel(models.Model):
	messenger_user_id = models.CharField(max_length=200, null=True)
	first_name = models.CharField(max_length=200, null=True)
	last_name = models.CharField(max_length=200, null=True)
	gender = models.CharField(max_length=200, null=True)
	phone_number = models.CharField(max_length=200, null=True)
	package = models.CharField(max_length=200, null=True)
	label = models.CharField(max_length=200, null=True)
	email = models.CharField(max_length=200, null=True)
	ref = models.CharField(max_length=200, null=True)
	original_ref = models.CharField(max_length=200, null=True)
	timezone = models.CharField(max_length=200, null=True)
	locale = models.CharField(max_length=200, null=True)
	source = models.CharField(max_length=200, null=True)
	last_seen = models.CharField(max_length=200, null=True)
	signed_up = models.CharField(max_length=200, null=True)
	last_visited_block_name = models.CharField(max_length=200, null=True)
	last_visited_block_id = models.CharField(max_length=200, null=True)
	last_clicked_button_name = models.CharField(max_length=200, null=True)
	status = models.CharField(max_length=200, null=True)
	promotion = models.CharField(max_length=300, null=True)
	CRMID = models.CharField(max_length=200, null=True)

	def __str__(self):
		return self.messenger_user_id

class LCProvinceModel(models.Model):
	country_code = models.CharField(max_length=2, default='VN')
	code = models.CharField(max_length=5, null=True)
	province_name = models.CharField(max_length=200, null=True)
	province_name_local = models.CharField(max_length=200, null=True)
	province_name_convert = models.CharField(max_length=200, null=True)
	active = models.IntegerField(max_length=2, null=True)

	def __str__(self):
		return self.province_name

class LCDistrictModel(models.Model):
	country_code = models.CharField(max_length=2, default='VN')
	province_id = models.IntegerField(max_length=5, null=True)
	district_name = models.CharField(max_length=200, null=True)
	district_name_local = models.CharField(max_length=200, null=True)
	district_name_convert = models.CharField(max_length=200, null=True)
	active = models.IntegerField(max_length=2, null=True)

	def __str__(self):
		return self.district_name

class LCWardModel(models.Model):
	country_code = models.CharField(max_length=2, default='VN')
	commune_name = models.CharField(max_length=200, null=True)
	commune_name_local = models.CharField(max_length=200, null=True)
	commune_name_convert = models.CharField(max_length=200, null=True)
	district_id = models.IntegerField(max_length=5, null=True)
	province_id = models.IntegerField(max_length=5, null=True)
	active = models.IntegerField(max_length=2, null=True)

	def __str__(self):
		return self.commune_name