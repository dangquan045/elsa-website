import time
from django.http import HttpRequest
from api.views import WebhookZoho
from django.core.management import BaseCommand


def func():
    x = {
    'amount': '1706000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA KHÔNG GIỚI HẠN',
    'stage': 'Proposal/Price Quote',
    'phone': '0945743542',
    'deal_name': 'Thanh',
    'voucher_code': 'TELVI01LI81CIR9X2',
    'deal_id': '3360854000082680254',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'doantthanh@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '489000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0387485289',
    'deal_name': 'Lê Phương Trang',
    'voucher_code': 'TELVI011Y50GYYTMYJRMUZQ',
    'deal_id': '3360854000082571656',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'Phuongtrang2105@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0947040990',
    'deal_name': 'Vũ Huy Toàn',
    'voucher_code': 'TELVI013M0WJ65LD',
    'deal_id': '3360854000081848843',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'toanhuyvu@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '689000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0912573608',
    'deal_name': 'Ngan Chu',
    'voucher_code': 'TELVI011Y30GP2GFP',
    'deal_id': '3360854000081660884',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'noinfor608@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '489000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0372617796',
    'deal_name': 'Hà Vân Anh',
    'voucher_code': 'TELVI011Y50HFRDEZRYGE2Q',
    'deal_id': '3360854000082101257',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'vananhha217@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '895000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0976760256',
    'deal_name': 'Lương Quốc Thịnh',
    'voucher_code': 'TELVI011Y10JC7KKM',
    'deal_id': '3360854000082087824',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'thinh792017@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '895000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0347431795',
    'deal_name': 'Hùng',
    'voucher_code': 'TELVI011Y10YUWLBD',
    'deal_id': '3360854000082346712',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'vanhung.camkhe@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '1100000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA KHÔNG GIỚI HẠN',
    'stage': 'Proposal/Price Quote',
    'phone': '0903249936',
    'deal_name': 'Mai Nguyễn',
    'voucher_code': 'TELVI01LI88AWU567',
    'deal_id': '3360854000082392160',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'mainguyen299@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0859838383',
    'deal_name': 'Chị Vân',
    'voucher_code': 'TELVI013M0ZCV84R',
    'deal_id': '3360854000082131913',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'noinfor764@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '1706000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA KHÔNG GIỚI HẠN',
    'stage': 'Proposal/Price Quote',
    'phone': '0945743542',
    'deal_name': 'Thanh',
    'voucher_code': 'TELVI01LI81CIR9X2',
    'deal_id': '3360854000082680254',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'doantthanh@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0947040990',
    'deal_name': 'Vũ Huy Toàn',
    'voucher_code': 'TELVI013M0WJ65LD',
    'deal_id': '3360854000081848843',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'toanhuyvu@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '895000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0976760256',
    'deal_name': 'Lương Quốc Thịnh',
    'voucher_code': 'TELVI011Y10JC7KKM',
    'deal_id': '3360854000082087824',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'thinh792017@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '489000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0372617796',
    'deal_name': 'Hà Vân Anh',
    'voucher_code': 'TELVI011Y50HFRDEZRYGE2Q',
    'deal_id': '3360854000082101257',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'vananhha217@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0859838383',
    'deal_name': 'Chị Vân',
    'voucher_code': 'TELVI013M0ZCV84R',
    'deal_id': '3360854000082131913',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'noinfor764@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '1100000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA KHÔNG GIỚI HẠN',
    'stage': 'Proposal/Price Quote',
    'phone': '0903249936',
    'deal_name': 'Mai Nguyễn',
    'voucher_code': 'TELVI01LI88AWU567',
    'deal_id': '3360854000082392160',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'mainguyen299@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '489000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0387485289',
    'deal_name': 'Lê Phương Trang',
    'voucher_code': 'TELVI011Y50GYYTMYJRMUZQ',
    'deal_id': '3360854000082571656',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'Phuongtrang2105@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '689000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0912573608',
    'deal_name': 'Ngan Chu',
    'voucher_code': 'TELVI011Y30GP2GFP',
    'deal_id': '3360854000081660884',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'noinfor608@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '895000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0347431795',
    'deal_name': 'Hùng',
    'voucher_code': 'TELVI011Y10YUWLBD',
    'deal_id': '3360854000082346712',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'vanhung.camkhe@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0946354358',
    'deal_name': 'Bảo Bảo',
    'voucher_code': 'TELVI013M0ZG6NIT',
    'deal_id': '3360854000082575158',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'kieutrongviet180792@gmail.com',


    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '689000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0336168917',
    'deal_name': 'Tống Hoàng Quân',
    'voucher_code': 'TELVI011Y30U3GUCG',
    'deal_id': '3360854000082688114',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'thuytuan.namcuong@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '689000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 1 NĂM',
    'stage': 'Proposal/Price Quote',
    'phone': '0336168917',
    'deal_name': 'Tống Hoàng Quân',
    'voucher_code': 'TELVI011Y30U3GUCG',
    'deal_id': '3360854000082688114',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'thuytuan.namcuong@gmail.com',

    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())
    time.sleep(1)
    x = {
    'amount': '289000',
    'package_sold': 'KHÓA HỌC NÓI TIẾNG ANH ELSA 3 THÁNG',
    'stage': 'Proposal/Price Quote',
    'phone': '0946354358',
    'deal_name': 'Bảo Bảo',
    'voucher_code': 'TELVI013M0ZG6NIT',
    'deal_id': '3360854000082575158',
    'Token-Hook': 'ElsaZohoXXXXXXX',
    'payment_method': 'COD',
    'email': 'kieutrongviet180792@gmail.com',
    }
    request = HttpRequest()
    request.POST._mutable = True
    request.POST.update(x)
    print(WebhookZoho().post(request).serialize())


class Command(BaseCommand):
    help = ''

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        func()
