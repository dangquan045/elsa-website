import base64
import json
import os

from httmock import urlmatch, HTTMock, all_requests, response
import requests
from urllib import parse
from django.core.management.base import BaseCommand
import unittest
import copy

from elsawebsite.utils import crm_client_handler
from .zoho_data_sample import lead_data
# Write your test case here
from elsawebsite.utils.affiliate_tracking import get_class, Affiliate


"""
Note: before test, comment the @_retry decorator in affiliate_tracking.py
"""

@all_requests
def response_content(url, request):
    # if 'zohoapis' in url:
    #     return response(200, json.dumps(lead_data), None, None, 5, request)
        # return {'status_code': 200, 'content': json.dumps(lead_data)}
    return {'status_code': 200, 'request': request, 'url': url, 'content': json.dumps(lead_data)}


# @urlmatch(netloc=r'(.*\.)?www.zohoapis.com$')
# def zoho_mock(url, request):
#     return {'status_code': 200, 'text': json.dumps(lead_data)}


class Test(unittest.TestCase):
    click_id = 'test_please_ignore'  # random?
    _ = {
        'Affiliate_ACCESSTRADE': 'AccessTrade',
        'Affiliate_ADPIA': 'Adpia',
        'Affiliate_dinos': 'Dinos',
    }
    cookie = {
        '_aff_sid': 'AccessTrade',
        'APINFO': 'Adpia',
        'PARTNER_CLICKID': 'Dinos'
    }
    body_test_key = {
        'Affiliate_ACCESSTRADE': ['transaction_id', 'tracking_id', 'items[0].id'],
        'Affiliate_ADPIA': ['order_code', 'clickid', "product_code"],
        'Affiliate_dinos': ['transaction_id', 'click_id', 'prd_code']
    }
    status = {
        'Affiliate_ACCESSTRADE': ['status', 1, 2],
        'Affiliate_ADPIA': ['order_status', 'approved', "rejected"],
        'Affiliate_dinos': ['status', 'approved', 'reject']
    }
    ADPIA_MERCHANT_ID = os.getenv('ADPIA_MERCHANT_ID')
    ADPIA_MERCHANT_PASSWORD = os.getenv('ADPIA_MERCHANT_PASSWORD')
    token = base64.b64encode(f'{ADPIA_MERCHANT_ID}: {ADPIA_MERCHANT_PASSWORD}'.encode('ascii')).decode('ascii')
    urls = {
        'Affiliate_ACCESSTRADE': ['https://api.accesstrade.vn/v1/postbacks/conversions', 'post', 'put',
                                  f'Token {os.getenv("ACCESSTRADE_KEY")}'],
        'Affiliate_ADPIA': ['https://api.adpia.vn/merchant/postback/elsa', 'post', 'post',
                            f'Authorization {token}'],
        'Affiliate_dinos': ['https://api.dinos.vn/api/v1/post_back_campaign_redirect', 'get', 'get']
    }

    def test_picking_affiliate(self):
        for lead_source in self._:
            # Affiliate (class name)
            self.assertEqual(self._[lead_source], get_class(lead_source).class_name)
            # url
            self.assertEqual(self.urls[lead_source][0], get_class(lead_source).url)

    def test_click_id_on_cookie(self):
        for lead_source in self._:
            self.assertEqual(self._[lead_source], get_class(lead_source).get_clickid(None, self.cookie))

    def test_prepare_new_body(self):
        record_id, package, click_id, price, discount, name, phone, c_email, transaction_time = \
            'record_id', 'package', 'click_id', 'price', 'discount', 'name', 'phone', 'c_email', ''
        for lead_source in self._:
            _class = get_class(lead_source)
            body = _class._prepare_new_body(record_id, package, click_id, price, discount,
                                            name=name, phone=phone, c_email=c_email, transaction_time='')
            # record_id
            self.assertEqual(body[self.body_test_key[lead_source][0]], record_id)
            # click_id
            self.assertEqual(body[self.body_test_key[lead_source][1]], click_id)
            # package
            self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]), package)

    def test_prepare_close_body(self):
        transaction_id = 'transaction_id'
        product_code = 'membership'
        close = 'lost'
        click_id = 'click_id'
        reason = 'reason'
        price = 0
        for lead_source in self._:
            _class = get_class(lead_source)
            body = _class._prepare_close_body(transaction_id, product_code=product_code, close='lost',
                                              click_id=click_id, reason=reason, price=price)
            # transaction_id (record id, lead id)
            self.assertEqual(body[self.body_test_key[lead_source][0]], transaction_id)
            if lead_source == 'Affiliate_dinos':
                # click_id
                self.assertEqual(body[self.body_test_key[lead_source][1]], click_id)
            # Package
            self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]), product_code)
            # status (lost = reject)
            self.assertEqual(self.get_value(body, self.status[lead_source][0]), self.status[lead_source][2])

    def test_prepare_api_new_order(self):
        with HTTMock(response_content):
            methods = ['COD', 'PAYOO']
            record_id = 'lead_id'
            for method in methods:
                for lead_source in self._:
                    res = Affiliate.postback_new(lead_source, 'web_tracking_lead_source', record_id, cookie=self.cookie,
                                                 method=method)
                    self.assertEqual(res.status_code, 200)
                    # url
                    self.assertTrue(self.urls[lead_source][0] in res.url)
                    # method
                    self.assertEqual(self.urls[lead_source][1], res.request.method.lower())
                    if lead_source != 'Affiliate_dinos':
                        self.assertEqual(self.urls[lead_source][3], res.request.headers['Authorization'])
                        body = json.loads(res.request.body.decode())
                    else:
                        body = self.search_to_json(res.url)

                    # record_id
                    self.assertEqual(body[self.body_test_key[lead_source][0]], record_id)
                    # click id
                    self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    # Package
                    self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]),
                                     lead_data['data'][0]["Package"])

    def test_prepare_api_close_order(self):
        with HTTMock(response_content):
            methods = ['COD', 'PAYOO']
            record_id = 'lead_id'
            for method in methods:
                for lead_source in self._:
                    res = Affiliate.postback_lost(lead_source, '', record_id,
                                                  membership=lead_data['data'][0]["Package"], price=0, reason="",
                                                  cookie=self.cookie)
                    self.assertEqual(res.status_code, 200)
                    # url
                    self.assertTrue(self.urls[lead_source][0] in res.url)
                    # method
                    self.assertEqual(self.urls[lead_source][2], res.request.method.lower())
                    if lead_source != 'Affiliate_dinos':
                        # header
                        self.assertEqual(self.urls[lead_source][3], res.request.headers['Authorization'])
                        body = json.loads(res.request.body.decode())
                        # self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    else:
                        body = self.search_to_json(res.url)
                        # test click id
                        self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    # record_id
                    self.assertEqual(body[self.body_test_key[lead_source][0]], record_id)
                    # Package
                    self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]),
                                     lead_data['data'][0]["Package"])
                    # Satus (lost = reject)
                    self.assertEqual(self.get_value(body, self.status[lead_source][0]), self.status[lead_source][2])

    def test_prepare_apis_order(self):
        with HTTMock(response_content):
            methods = ['COD', 'PAYOO']
            record_id = 'lead_id'
            for method in methods:
                for lead_source in self._:
                    payment_info = {
                        'membership': lead_data['data'][0]["Package"],
                        'price': 0,
                        'discount': 0,
                        'phone': 'phone',
                        'name': 'name',
                        'email': 'email'
                    }
                    # not close
                    res = Affiliate.postback(lead_source, '', record_id, payment_info, method=method.upper(),
                                             cookie=self.cookie, close=False)
                    self.assertEqual(res.status_code, 200)
                    # url
                    self.assertTrue(self.urls[lead_source][0] in res.url)
                    # method
                    self.assertEqual(self.urls[lead_source][1], res.request.method.lower())
                    if lead_source != 'Affiliate_dinos':
                        # header
                        self.assertEqual(self.urls[lead_source][3], res.request.headers['Authorization'])
                        body = json.loads(res.request.body.decode())
                    else:
                        body = self.search_to_json(res.url)

                    # record id
                    self.assertTrue(record_id in body[self.body_test_key[lead_source][0]])
                    # click_id
                    self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    # Package
                    self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]),
                                     lead_data['data'][0]["Package"])
                    # close won
                    res = Affiliate.postback(lead_source, '', record_id, payment_info, method=method.upper(),
                                             cookie=self.cookie, close='won')
                    self.assertEqual(res.status_code, 200)
                    # url
                    self.assertTrue(self.urls[lead_source][0] in res.url)
                    # Method
                    self.assertEqual(self.urls[lead_source][2], res.request.method.lower())
                    if lead_source != 'Affiliate_dinos':
                        # header
                        self.assertEqual(self.urls[lead_source][3], res.request.headers['Authorization'])
                        body = json.loads(res.request.body.decode())
                        # self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    else:
                        body = self.search_to_json(res.url)
                        # test click id
                        self.assertEqual(body[self.body_test_key[lead_source][1]], self._[lead_source])
                    # record id
                    self.assertTrue(record_id in body[self.body_test_key[lead_source][0]])
                    # Package
                    self.assertEqual(self.get_value(body, self.body_test_key[lead_source][2]),
                                     lead_data['data'][0]["Package"])
                    # Satus (won = approved)
                    self.assertEqual(self.get_value(body, self.status[lead_source][0]), self.status[lead_source][1])

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    def get_value(self, obj, key):
        keys = key.split('.')
        tmp = copy.deepcopy(obj)
        for _ in keys:
            k = _.split('[')
            tmp = tmp[k[0]]
            if len(k) > 1:
                i = k[1].split(']')[0]
                tmp = tmp[int(i)]
        return tmp


class Command(BaseCommand):
    help = 'Description: this is dummy test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        tests = unittest.TestSuite(map(Test, unittest.getTestCaseNames(Test, prefix='test')))
        unittest.TextTestRunner(verbosity=2).run(tests)
        pass
