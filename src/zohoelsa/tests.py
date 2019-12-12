from django.test import TestCase
from zohoelsa.models import Leads
import requests
#
# # Create your tests here.
# class LeadsModelTest(TestCase):
# 	url = "http://127.0.0.1:8000"
# 	email = "testemail@gmail.com"
# 	membership = "lifetime_membership"
# 	name = "Test Name"
# 	phone = "2818888888"
# 	lead_source = "test_lead"
# 	street = "1234 test address"
#
# 	def test_new_leads_should_have_crmid(self):
# 		body = {
# 			"email": self.email,
# 			"membership": self.membership,
# 			"name": self.name,
# 			"phone": self.phone,
# 			"lead_source": self.lead_source,
# 			"facebook_adset": " ",
# 			"utm_source": "",
# 			"utm_campaign": "",
# 		}
#
# 		test_url = self.url + "/payment"
# 		response = requests.post(test_url, data=body)
# 		# lead = Leads.objects.all()
# 		lead = Leads.objects.get(email=self.email)
# 		self.assertTrue(lead.CRMID != None)

# from django.test import TestCase
#
#
# class LeadsModelTest(TestCase):
#
# 	def test_string_representation(self):
# 		self.assertEqual("vien", "van")
