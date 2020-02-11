import unittest
import hashlib
import requests
from django.test import TestCase
from .models import ChatFuelModel, Raffle
# Create your tests here.


class FPTTest(unittest.TestCase):
	m = hashlib.sha256()
	phone = "0974338140"
	content_sms = "abcxyz"
	membership = "lifetime_membership"
	m.update(bytes(phone, 'utf-8'))
	m.update(bytes(content_sms, 'utf-8'))
	m.update(bytes(membership, 'utf-8'))
	m.update(bytes("elsafpt", 'utf-8'))
	json = {
		"hash": m.hexdigest(), #(sha256(phone+content_sms+product_name +constant_string))
		"phone": phone,
		"content_sms": content_sms,
		"membership": membership
	}
	url = "localhost:8000/api/getcode"

	def setUp(self):
		pass

	def should_return_voucher_code(self):
		print("running this test")
		headers = {"Content-Type": "Application/JSON"}
		response = requests.post(self.url, json=self.json, headers=headers)
		print(response.text)
		self.assertEqual(response.status_code,200)


class ChatTestCase(TestCase):
		def setUp(self):
			x = {
				"messenger_user_id": "3141753589232075",
				"first_name": "Phạm",
				"last_name": "Minh",
				"gender": "male",
				"profile_pic_url": "https://platform-lookaside.fbsbx.com/platform/profilepic/?psid=3141753589232075&width=1024&ext=1578111836&hash=AeRHPrb0bOeopLlA",
				"timezone": "7",
				"locale": "en_US",
				"source": "Preview button",
				"last_seen": "2019-12-05 04:28:19",
				"signed_up": "2019-12-05 04:23:55",
				"sessions": 1,
				"last_visited_block_name": "LEAD FORM",
				"last_visited_block_id": "5dda402e137ee50001003285",
				"last_clicked_button_name": "Gói Học 1 Năm",
				"CRMID": "",
				"status": "New",
				"promotion": ""
			}
			ChatFuelModel.objects.create(**x)

		def test_query(self):
			code = ChatFuelModel.objects.get(messenger_user_id="3141753589232075")
			assert code.first_name == "Phạm"


class TestRaffle(TestCase):
	def setUp(self):
		pass

	def test_id(self):
		hung = Raffle.new('hung.vu@elasnow.io')
		vu = Raffle.new('hung.vu@elasnow.io')
		assert hung.id == 1
		assert vu.id == 2


if __name__ == '__main__':
	unittest.main()
