import unittest
import requests
import hashlib
import json

class TestVNOperations(unittest.TestCase):
	url = "http://127.0.0.1:8080"
	email = "testemail@gmail.com"
	membership = "lifetime_membership"
	name = "Test Name"
	phone = "2818888888"
	lead_source = "test_lead"
	street = "1234 test address"

	def setUp(self):
		pass

	# def testVNLandingPage(self):
	# 	test_url = self.url + "/payment1"
	#
	# 	body = {
	# 		"email": self.email,
	# 		"membership": self.membership,
	# 		"name": self.name,
	# 		"phone": self.phone,
	# 		"lead_source": self.lead_source,
	# 		"facebook_adset": " ",
	# 		"utm_source": "",
	# 		"utm_campaign": "",
	# 	}
	# 	response = requests.post(test_url, data=body)
	# 	self.assertTrue(200, response.status_code)

	# def testCODPaymentMethod(self):
	# 	street = self.street
	# 	record_id = "3360854000014357034"
	# 	email = self.email
	# 	name = self.name
	# 	phone = self.phone
	# 	payment_method = "CODPayment"
	# 	PARAMS = {
	# 		'Street': street,
	# 		'record_id': record_id,
	# 		'email': email,
	# 		'name': name,
	# 		'phone': phone,
	# 		'payment_method': payment_method
	# 	}
	# 	# r = requests.get(url = URL, params = PARAMS)s
	# 	test_url = self.url + "/payment"
	# 	response = requests.get(test_url, params = PARAMS)
	# 	self.assertTrue(200, response.status_code)

	# def testFPT(self):
	# 	m = hashlib.sha256()
	# 	phone = "0974338140"
	# 	content_sms = "z9Q6Dgtwry"
	# 	membership = "lifetime_membership"
	# 	m.update(bytes(phone, 'utf-8'))
	# 	m.update(bytes(content_sms, 'utf-8'))
	# 	m.update(bytes(membership, 'utf-8'))
	# 	m.update(bytes("elsafpt", 'utf-8'))
	#
	# 	request_json = {
	# 		"hash": m.hexdigest(), #(sha256(phone+content_sms+product_name +constant_string))
	# 		"phone": phone,
	# 		"content_sms": content_sms,
	# 		"membership": membership
	# 	}
	# 	print(request_json)
	# 	#url = "http://localhost:8080/api/getcode"
	# 	url = "https://elsaspeak.com/api/getcode"
	# 	headers = {"Content-Type": "Application/JSON"}
	# 	response = requests.post(url, json=request_json, headers=headers)
	# 	print("response.text", response.text)
	# 	self.assertEqual(response.status_code,200)
	# 	self.assertTrue(json.loads(response.text)["voucher"])



if __name__ == '__main__':
	unittest.main()
