import unittest
import hashlib
import requests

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
		response = requests.post(self.url, json=json, headers=headers)
		print(response.text)
		self.assertEqual(response.status_code,200)


# FPTTest.should_return_voucher_code(self)

if __name__ == '__main__':
	unittest.main()
