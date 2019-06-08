from django.db import models

# Create your models here.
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
