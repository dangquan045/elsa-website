import copy
import json
import re
import uuid
from datetime import timedelta

from django.contrib.postgres.fields import JSONField
from django.db import models, IntegrityError, transaction
from django.db.models import F
from django.utils import timezone


def next_days():
    return timezone.now() + timedelta(days=1)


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


class DbGsheet(models.Model):
    sheet_name = models.CharField(max_length=200)
    row = JSONField(null=True, blank=True)
    email = models.CharField(max_length=100, null=True, blank=True)
    flag = models.BooleanField(default=True, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, sheet_name, row, email):
        return cls.objects.create(sheet_name=sheet_name, row=row, email=email[:100])

    @classmethod
    def news(cls, sheet_name, rows, email):
        objs = [cls(sheet_name=sheet_name, row=row, email=email[:100]) for row in rows]
        return cls.objects.bulk_create(objs)


class Gsheet(models.Model):
    function = models.CharField(max_length=60)
    args = models.CharField(max_length=1000)
    kwargs = models.CharField(max_length=1000)
    flag = models.BooleanField(default=False)
    reason = models.CharField(max_length=100)

    email = models.CharField(max_length=100, null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.function}(args={self.args}, kwargs={self.kwargs})'

    @classmethod
    def get_by_id(cls, id):
        return cls.objects.filter(id=id, flag=False)

    @classmethod
    def get_by_email(cls, email):
        return cls.objects.filter(email=email, flag=False)

    @classmethod
    def get_fail_cases(cls):
        return cls.objects.filter(flag=False)

    @classmethod
    def new(cls, function, args_dumped, kwarg_dumped, reason=''):
        try:
            email = str(json.loads(args_dumped)[3])[:100]
        except:
            email = ''
        return cls.objects.create(function=function, args=args_dumped, kwargs=kwarg_dumped, reason=reason, email=email)


class Voucher(models.Model):
    voucher_type = models.CharField(max_length=50)
    voucher = models.CharField(max_length=300)
    membership = models.CharField(max_length=30)
    prefix = models.CharField(max_length=20)
    price = models.FloatField()
    flag = models.BooleanField(default=False)

    email = models.CharField(max_length=100, null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.voucher}'

    class Meta:
        indexes = [
            models.Index(fields=['voucher'], name='voucher_voucher_idx'),
            models.Index(fields=['prefix', 'membership', 'price', 'flag'], name='voucher_search_idx'),
        ]

    @classmethod
    def get(cls, prefix, membership, price, voucher_type):
        return cls.objects.filter(prefix=prefix, membership=membership,
                                  price__lte=price * 1.1,
                                  price__gte=price * 0.9,
                                  flag=False,
                                  voucher_type=voucher_type)

    @classmethod
    def new(cls, voucher_type, voucher, membership, prefix, price):
        return cls.objects.create(voucher_type=voucher_type, voucher=voucher,
                                  membership=membership, prefix=prefix, price=price)

    # @classmethod
    # def update_email(cls, voucher, email):
    #     cls.objects.filter(voucher=voucher).update(email=email, flag=True)


class CodID(models.Model):
    id = models.CharField(max_length=36, primary_key=True)
    voucher_code = models.CharField(max_length=200, null=True, blank=True)
    phone = models.CharField(max_length=24, null=True, blank=True)

    def __str__(self):
        if self.id:
            return self.id
        return None

    def get_voucher(self):
        if self.voucher_code:
            return self.voucher_code
        return None

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            return cls.objects.update_or_create(defaults=kwargs, id=kwargs.get('id', ''))
        except:
            return None


class FreeVoucherO(models.Model):
    sms_prefix = 'covid'
    sms_code = models.CharField(max_length=16, primary_key=True)
    sms_number = models.CharField(max_length=8, null=True, blank=True)
    phone = models.CharField(max_length=20)
    email = models.CharField(max_length=200, null=True, blank=True)
    name = models.CharField(max_length=200, null=True, blank=True)
    voucher = models.CharField(max_length=300, null=True, blank=True)
    quantity = models.IntegerField(default=0, null=True, blank=True)
    submit_form = models.TextField(null=True, blank=True)
    image = models.TextField(null=True, blank=True)
    json_data = JSONField(null=True, blank=True)
    country = models.CharField(max_length=20, null=True, blank=True)
    utm_source = models.CharField(max_length=200, null=True, blank=True)

    expire = models.DateTimeField(default=next_days)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    # indexes = [
    # 	models.Index(fields=['phone'], name='phone_idx'),
    # 	# models.Index(fields=['email'], name='email_idx'),
    # ]

    @classmethod
    def get(cls, sms_code):
        try:
            return cls.objects.get(sms_code=sms_code)
        except cls.DoesNotExist:
            return None

    @classmethod
    def filter(cls, sms_code, phone):
        try:
            return cls.objects.filter(sms_code=sms_code, phone=phone)[0]
        except IndexError:
            return None

    @classmethod
    def query(cls, phone):
        return sum(cls.objects.filter(phone=phone).values_list('quantity', flat=True))

    @classmethod
    def query_email(cls, email):
        return sum(cls.objects.filter(email=email).values_list('quantity', flat=True))

    @classmethod
    def get_email_voucher(cls, email):
        try:
            return cls.objects.filter(email=email, voucher__isnull=False)[0].voucher
        except IndexError:
            return None

    @classmethod
    def get_phone_voucher(cls, phone):
        try:
            return cls.objects.filter(phone=phone, voucher__isnull=False)[0].voucher
        except IndexError:
            return None

    @classmethod
    def get_voucher(cls, param, verify='sms_code'):
        if verify == 'sms_code':
            _ = cls.get(param)
            if _:
                return _.voucher
        elif verify == 'phone':
            return cls.get_phone_voucher(param)
        elif verify == 'email':
            return cls.get_email_voucher(param)
        return None

    @classmethod
    def get_phone_sms_number(cls, phone):
        try:
            return cls.objects.filter(phone=phone, sms_number__isnull=False)[0].sms_number
        except IndexError:
            return None

    @classmethod
    def get_phone(cls, sms_code):
        try:
            return cls.objects.get(sms_code=sms_code).phone
        except cls.DoesNotExist:
            return None

    def still_effective(self):
        if timezone.now() - timedelta(days=2) > self.expire:
            return False
        return True

    def save_voucher(self, voucher):
        self.quantity += 1
        ls = f'{self.voucher}, ' if self.voucher else ''
        self.voucher = f'{ls}{voucher}'
        self.save()

    @classmethod
    def save_voucher_o(cls, sms_code, voucher):
        cls.objects.filter(sms_code=sms_code).update(voucher=voucher, quantity=F('quantity') + 1)

    @classmethod
    def save_sms_number(cls, sms_code, sms_number):
        cls.objects.filter(sms_code=sms_code).update(sms_number=sms_number)

    @classmethod
    def save_sms_number_and_voucher(cls, sms_code, sms_number, voucher):
        cls.objects.filter(sms_code=sms_code).update(sms_number=sms_number, voucher=voucher, quantity=F('quantity') + 1)

    @staticmethod
    def is_valid_email(email):
        return re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email)

    @classmethod
    def new(cls, submit_form, verify_by='phone', prefix=sms_prefix):
        phone = submit_form.get('phone')
        email = submit_form.get('email')
        if verify_by == 'phone':
            if not phone:
                raise ValueError('Invalid: phone is null')
            # if len(phone) < 10 or len(phone) > 11:
            #     raise ValueError('Invalid: phone is invalid')
            # if phone[0] == "0":
            # 	phone = phone[1:]

            if cls.query(phone) >= 1:
                raise ValueError('Invalid: phone is used')
        elif verify_by == 'email':
            if not email:
                raise ValueError('Invalid: email is null')
            if not cls.is_valid_email(email):
                raise ValueError('Invalid: email is invalid')

            if cls.query_email(email) >= 1:
                raise ValueError('Invalid: email is used')
        name = submit_form.get('name')
        _image64 = submit_form.pop('image', None)
        _country = submit_form.get('country')
        _utm_source = submit_form.get('utm_source')
        _submit_form = json.dumps(submit_form)
        sms_code = f"{prefix[:8]}{str(uuid.uuid4()).replace('-', '')[:8]}"
        try:
            return cls.objects.create(sms_code=sms_code, phone=phone, email=email, name=name, image=_image64,
                                      submit_form=submit_form, utm_source=_utm_source, country=_country,
                                      quantity=0, json_data=submit_form)
        except:
            try:
                sms_code = f"{prefix}{str(uuid.uuid4()).replace('-', '')[:8]}"
                while cls.get(sms_code):
                    sms_code = f"{prefix}{str(uuid.uuid4()).replace('-', '')[:8]}"
                return cls.objects.create(sms_code=sms_code, phone=phone, email=email, name=name, image=_image64,
                                          submit_form=submit_form, utm_source=_utm_source, country=_country,
                                          quantity=0, json_data=submit_form)
            except:
                sms_code = f"{prefix}{str(uuid.uuid4()).replace('-', '')[:8]}"
                return cls.objects.create(sms_code=sms_code, phone=phone, email=email, name=name, image=_image64,
                                          submit_form=submit_form, utm_source=_utm_source, country=_country,
                                          quantity=0, json_data=submit_form)


class FreeVoucher(FreeVoucherO):
    sms_prefix = 'covid'

    class Meta:
        indexes = [
            models.Index(fields=['phone'], name='phone_idx'),
            models.Index(fields=['email'], name='email_idx'),
        ]


class FreeVoucherAll(FreeVoucherO):
    sms_prefix = 'covallv'

    class Meta:
        indexes = [
            models.Index(fields=['phone'], name='all_phone_idx'),
            models.Index(fields=['email'], name='all_email_idx'),
        ]


def get_model(prefix):
    return FreeVoucher


class LCProvinceModel(models.Model):
    country_code = models.CharField(max_length=2, default='VN')
    code = models.CharField(max_length=5, null=True)
    province_name = models.CharField(max_length=200, null=True)
    province_name_local = models.CharField(max_length=200, null=True)
    province_name_convert = models.CharField(max_length=200, null=True)
    active = models.IntegerField(null=True)

    def __str__(self):
        return self.province_name


class LCDistrictModel(models.Model):
    country_code = models.CharField(max_length=2, default='VN')
    province_id = models.IntegerField(null=True)
    district_name = models.CharField(max_length=200, null=True)
    district_name_local = models.CharField(max_length=200, null=True)
    district_name_convert = models.CharField(max_length=200, null=True)
    active = models.IntegerField(null=True)

    class Meta:
        indexes = [
            models.Index(fields=['country_code', 'province_id'], name='district_idx'),
            # models.Index(fields=['email'], name='email_idx'),
        ]

    def __str__(self):
        return self.district_name


class LCWardModel(models.Model):
    country_code = models.CharField(max_length=2, default='VN')
    commune_name = models.CharField(max_length=200, null=True)
    commune_name_local = models.CharField(max_length=200, null=True)
    commune_name_convert = models.CharField(max_length=200, null=True)
    district_id = models.IntegerField(null=True)
    province_id = models.IntegerField(null=True)
    active = models.IntegerField(null=True)

    class Meta:
        indexes = [
            models.Index(fields=['country_code', 'province_id', 'district_id'], name='ward_idx'),
            # models.Index(fields=['email'], name='email_idx'),
        ]

    def __str__(self):
        return self.commune_name


class SuccessPayment(models.Model):
    crm_id = models.CharField(max_length=160)
    lead_source = models.CharField(null=True, max_length=160)
    method = models.CharField(null=True, max_length=20)
    tracking_id = models.CharField(null=True, max_length=60)
    user_info = JSONField(null=True)
    payment_info = JSONField(null=True)
    discount_info = JSONField(null=True)
    campaign_info = JSONField(null=True)
    extra_info = JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['crm_id'], name='success_payment_crm_id_idx')
        ]

    @classmethod
    def new(cls, **kwargs):
        fields = ['crm_id', 'lead_source', 'method', 'user_info',
                  'payment_info', 'discount_info', 'campaign_info']
        model_data = {key: kwargs.get(key, '') for key in fields}
        extra_info = {
            key: kwargs.get(key, '') for key in kwargs if key not in fields
        }
        model_data['extra_info'] = extra_info
        return cls.objects.create(**model_data)

    @classmethod
    def update_or_create(cls, **kwargs):
        fields = ['crm_id', 'lead_source', 'method', 'user_info',
                  'payment_info', 'discount_info', 'campaign_info']
        unique_fields = ['crm_id']
        model_data = {key: kwargs.get(key, '') for key in fields}
        unique_data = {key: kwargs.get(key, '') for key in unique_fields}
        return cls.objects.update_or_create(defaults=model_data, **unique_data)

    @classmethod
    def get(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            return None


class ElsaModel(models.Model):
    unique_fields = ['id']
    data = JSONField(null=True)  # extra data
    created = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        abstract = True

    @classmethod
    def _get_one(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            return None

    @classmethod
    def _get_one_col(cls, col_name, **kwargs):
        try:
            obj = cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            obj = None
        try:
            return getattr(obj, col_name)
        except AttributeError:
            return ''

    @classmethod
    def _new(cls, fields, **kwargs):
        model_data = {key: kwargs.get(key, '') for key in fields}
        extra_info = {
            key: kwargs.get(key, '') for key in kwargs if key not in fields
        }
        model_data['data'] = extra_info
        return cls.objects.create(**model_data)

    @classmethod
    def _get_or_create(cls, required_fields, **kwargs):
        model_data = {key: kwargs.get(key, '') for key in required_fields}
        for field in required_fields:
            if field not in kwargs:
                raise ValueError(f'Missing {field}')
        unique_data = {key: kwargs.get(key, '') for key in cls.unique_fields}
        extra_info = {
            key: kwargs.get(key, '') for key in kwargs if key not in required_fields
        }
        model_data['data'] = extra_info
        return cls.objects.get_or_create(defaults=model_data, **unique_data)

    @classmethod
    def _update_or_create(cls, required_fields, **kwargs):
        model_data = {key: kwargs.get(key, '') for key in required_fields}
        for field in required_fields:
            if field not in kwargs:
                raise ValueError(f'Missing {field}')
        unique_data = {key: kwargs.get(key, '') for key in cls.unique_fields}
        extra_info = {
            key: kwargs.get(key, '') for key in kwargs if key not in required_fields
        }
        model_data['data'] = extra_info
        return cls.objects.update_or_create(defaults=model_data, **unique_data)


class Referral(ElsaModel):
    unique_fields = ['referral_id']
    user_id = models.CharField(max_length=100)
    referral_id = models.CharField(max_length=160, unique=True)

    @classmethod
    def new(cls, **kwargs):
        fields = ['user_id', 'referral_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['user_id', 'referral_id']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_referral_link(cls, user_id):
        referral = cls.objects.get(user_id=user_id)
        return referral.data.get('referral_link', '')


class ReferralPayment(ElsaModel):
    crm_id = models.CharField(max_length=160)
    referral_id = models.CharField(max_length=160)

    @classmethod
    def new(cls, **kwargs):
        fields = ['crm_id', 'referral_id']
        return cls._new(fields, **kwargs)


class PaypalPending(ElsaModel):
    unique_fields = ['tx']
    url = models.CharField(max_length=500, null=True)
    email = models.CharField(max_length=160, null=True)
    tx = models.CharField(max_length=160, unique=True, default='1')

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['url', 'email', 'tx']
        return cls._get_or_create(fields, **kwargs)

class PaymentFailCases(ElsaModel):
    unique_fields = ['tx']
    email = models.CharField(max_length=160, null=True)
    method = models.CharField(max_length=160, null=True)
    tx = models.CharField(max_length=160, default='1')
    message = models.CharField(max_length=255, null=True)
    flag = models.BooleanField(default=False)

    @classmethod
    def get_fail_case(cls, tx):
        return cls._get_one(tx=tx)

    @classmethod
    def update_status(cls, **kwargs):
        fields = ['tx', 'message', 'flag']
        return cls._update_or_create(fields, **kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        fields = ['tx', 'email', 'message', 'method']
        return cls._update_or_create(fields, **kwargs)


class PaypalUnverified(ElsaModel):
    unique_fields = ['tx']
    url = models.CharField(max_length=500, unique=True)
    email = models.CharField(max_length=160, null=True)
    tx = models.CharField(max_length=160, unique=True)
    check = models.BooleanField(default=False)
    real = models.BooleanField(default=False)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['url', 'email', 'tx']
        return cls._get_or_create(fields, **kwargs)


class TrackingLeadSource(ElsaModel):
    # To save lead info (query params, cookie) if the landing page submit  `web_tracking_lead_source` value
    # TODO: moving history + cleaning to speed up query
    unique_fields = ['crm_id']
    crm_id = models.CharField(max_length=160, unique=True)
    web_tracking_lead_source = models.TextField()

    @classmethod
    def get_tracking_data(cls, crm_id):
        return cls._get_one_col('data', crm_id=crm_id)

    @classmethod
    def get_tracking(cls, crm_id):
        return cls._get_one(crm_id=crm_id)

    @classmethod
    def get_tracking_lead_source(cls, crm_id):
        return cls._get_one_col('web_tracking_lead_source', crm_id=crm_id)
        # try:
        #     return cls.objects.get(crm_id=crm_id).web_tracking_lead_source
        # except cls.DoesNotExist:
        #     return ''

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['crm_id', 'web_tracking_lead_source']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def saving(cls, **kwargs):
        _ = cls._get_one(crm_id=kwargs['crm_id'])
        if _:
            data = _.data
            data.update(kwargs)
            _.data = data
            _.save()
            return _
        else:
            return cls.get_or_create(**kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        fields = ['crm_id', 'web_tracking_lead_source']
        return cls._update_or_create(fields, **kwargs)


class QuantityOrder(ElsaModel):
    unique_fields = ['order_id']
    order_id = models.CharField(max_length=160)
    crm_ids = models.TextField(null=True)  # list of crm_ids separate by comma
    bundle = models.TextField(null=True)  # bundle code: 2 x () + 1 x ()
    register_info = JSONField(null=True)
    cod_info = JSONField(null=True)
    payment_info = JSONField(null=True)

    @classmethod
    def get_crm_ids(cls, order_id):
        try:
            return cls.objects.get(order_id=order_id).crm_ids.split(',')
        except cls.DoesNotExist:
            return ''

    @classmethod
    def new(cls, **kwargs):
        fields = ['order_id', 'bundle', 'register_info']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['order_id', 'bundle', 'register_info']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        fields = ['order_id', 'crm_ids']
        return cls._update_or_create(fields, **kwargs)

    @classmethod
    def update_or_create_payment(cls, **kwargs):
        fields = ['order_id', 'payment_info']
        return cls._update_or_create(fields, **kwargs)


class FreeVoucherIpLimit(ElsaModel):
    unique_fields = ['ip', 'discount_code', 'membership']
    ip = models.CharField(max_length=30)
    discount_code = models.CharField(max_length=30)
    membership = models.CharField(max_length=30)
    voucher = models.CharField(max_length=300)

    class Meta:
        indexes = [
            models.Index(fields=['ip', 'discount_code', 'membership'], name='ip_free_idx')
        ]

    @classmethod
    def get_voucher(cls, ip, discount_code, membership):
        try:
            voucher = cls.objects.get(ip=ip, discount_code=discount_code, membership=membership).voucher
            if voucher:
                return voucher.split(',')
            else:
                return []
        except cls.DoesNotExist:
            return ''

    @classmethod
    def new(cls, **kwargs):
        fields = ['ip', 'discount_code', 'membership', 'voucher']
        return cls._new(fields, **kwargs)


class FreeVoucherPhoneLimit(ElsaModel):
    unique_fields = ['phone', 'campaign', 'membership']
    phone = models.CharField(max_length=30)
    campaign = models.CharField(max_length=30)
    membership = models.CharField(max_length=100)
    sms_number = models.CharField(max_length=8)
    voucher = models.CharField(max_length=300, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['phone', 'campaign', 'membership'], name='phone_free_idx')
        ]

    @classmethod
    def get_voucher(cls, phone, campaign, membership):
        try:
            voucher = cls.objects.filter(phone=phone, campaign=campaign, membership=membership).order_by('created').first().voucher
            if voucher:
                return voucher.split(',')
            else:
                return []
        except cls.DoesNotExist:
            return ''

    @classmethod
    def get_sms_number(cls, phone, campaign, membership):
        try:
            return cls.objects.filter(phone=phone, campaign=campaign, membership=membership).order_by('created').first().sms_number
        except cls.DoesNotExist:
            return ''
        except:
            return ''

    @classmethod
    def new(cls, **kwargs):
        fields = ['phone', 'campaign', 'membership', 'sms_number', 'voucher']
        return cls._new(fields, **kwargs)

    @classmethod
    def save_voucher(cls, **kwargs):
        fields = ['phone', 'campaign', 'membership', 'voucher']
        return cls._update_or_create(fields, **kwargs)

    @classmethod
    def get(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs)
        except cls.DoesNotExist:
            return None


class ChatbotLead(ElsaModel):
    unique_fields = ['messenger_user_id']
    name = models.CharField(max_length=100, null=True)
    phone = models.CharField(max_length=30, null=True)
    email = models.CharField(max_length=200, null=True)
    lead_id = models.CharField(max_length=30)
    messenger_user_id = models.CharField(max_length=60, unique=True)

    @classmethod
    def new(cls, **kwargs):
        fields = ['name', 'email', 'phone', 'lead_id', 'messenger_user_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_lead_id(cls, messenger_user_id):
        return cls._get_one_col('lead_id', messenger_user_id=messenger_user_id)

    @classmethod
    def get(cls, messenger_user_id):
        return cls._get_one(messenger_user_id=messenger_user_id)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['name', 'email', 'phone', 'messenger_user_id']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_or_create_with_lead(cls, **kwargs):
        fields = ['name', 'email', 'phone', 'messenger_user_id', 'lead_id']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def update_or_create_with_lead(cls, **kwargs):
        fields = ['name', 'email', 'phone', 'messenger_user_id', 'lead_id']
        return cls._update_or_create(fields, **kwargs)


class AffiliateTracking(models.Model):
    # Save affiliate failed job
    function = models.CharField(max_length=60)
    args = models.CharField(max_length=1000)
    kwargs = models.CharField(max_length=1000)
    flag = models.BooleanField(default=False)
    reason = models.CharField(max_length=100)

    crm_id = models.CharField(max_length=100, null=True, blank=True)
    tracking = models.CharField(max_length=100, null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.function}(args={self.args}, kwargs={self.kwargs})'

    @classmethod
    def get(cls, crm_id, tracking):
        try:
            return cls.objects.get(crm_id=crm_id, tracking=tracking)
        except cls.DoesNotExist:
            return None

    @classmethod
    def get_fail_cases(cls):
        return cls.objects.filter(flag=False)

    @classmethod
    def new(cls, function, args_dumped, kwarg_dumped, web_tracking_lead_source, crm_id, reason=''):
        return cls.objects.create(function=function, args=args_dumped, kwargs=kwarg_dumped, reason=reason[:100],
                                  tracking=str(web_tracking_lead_source)[:100], crm_id=str(crm_id)[:100])


class OrderVAT(ElsaModel):
    # This model need to improve (add order_no to handle the rare case: one lead_id can buy multiple times)
    # Other solution: mapping success payment package (need to add field package to this model)
    crm_id = models.CharField(max_length=160)  # not sure if crm_id is unique
    number = models.CharField(max_length=100)
    company = models.CharField(max_length=160)
    name = models.CharField(max_length=160, null=True)
    address = models.CharField(max_length=255)
    email = models.CharField(max_length=160)
    is_tracked = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=['crm_id', 'is_tracked'], name='ordervat_crm_id_idx')
        ]

    @classmethod
    def new(cls, **kwargs):
        fields = ['number', 'company', 'name', 'address', 'email', 'crm_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            # return cls.objects.update_or_create(defaults=kwargs, crm_id=kwargs.get('crm_id', ''), is_tracked=False)
            # Create new one
            return cls.objects.create(**kwargs)
        except IntegrityError:
            return None

    @classmethod
    def get(cls, crm_id):
        try:
            return cls.objects.filter(crm_id=crm_id, is_tracked=False).order_by('created').last()
        except (cls.DoesNotExist, IndexError):
            return None


class Subscription(ElsaModel):
    order_id = models.CharField(max_length=100, null=True, blank=True)
    tx = models.CharField(max_length=100, null=True, blank=True)
    crm_id = models.CharField(max_length=160)
    voucher_code = models.CharField(max_length=200, null=True, blank=True)
    email = models.CharField(max_length=200, null=True, blank=True)
    reason = models.TextField(null=True, blank=True)
    is_success = models.BooleanField(default=False)
    membership = models.CharField(max_length=80, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['crm_id', 'is_success', 'membership'], name='subscription_crm_id_idx'),
            models.Index(fields=['order_id'], name='subscription_order_id_idx'),
        ]

    @classmethod
    def new(cls, **kwargs):
        fields = ['email', 'membership', 'crm_id', 'order_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def clone(cls, obj):
        obj_new = copy.deepcopy(obj)
        obj_new.pk = None
        return obj_new

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            return cls.objects.update_or_create(defaults=kwargs, id=kwargs.get('id', ''))
        except IntegrityError:
            return None

    @classmethod
    def get(cls, **kwargs):
        try:
            return cls.objects.filter(**kwargs).latest('id')
        except cls.DoesNotExist:
            return None


class PaypalPayment(ElsaModel):
    unique_fields = ['transaction_id']
    transaction_id = models.CharField(max_length=100, unique=True)
    issue = models.CharField(max_length=100, null=True)
    handled = models.BooleanField(default=False)
    voucher = models.CharField(max_length=300, null=True)

    class Meta:
        indexes = [
            models.Index(fields=['handled', 'created'], name='paypal_handled_idx'),
            # models.Index(fields=['handled', 'created', 'issue'], name='paypal_issue_idx'),
        ]

    @classmethod
    def exist(cls, transaction_id):
        if cls.objects.filter(transaction_id=transaction_id).count() > 0:
            return True
        return False

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['transaction_id']
        if kwargs.get('issue'):
            fields.append('issue')
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_cases(cls):
        # No issue cases
        return cls.objects.filter(handled=False, issue__isnull=True, created__lt=timezone.now() - timedelta(seconds=30))[:10]

    @classmethod
    def get_first(cls):
        return cls.objects.filter(handled=False,
                                  # issue__isnull=False,
                                  created__lt=timezone.now() - timedelta(seconds=30))[:1]


class MojoPayment(ElsaModel):
    unique_fields = ['transaction_id']
    transaction_id = models.CharField(max_length=100, unique=True)
    issue = models.CharField(max_length=100, null=True)
    handled = models.BooleanField(default=False)
    voucher = models.CharField(max_length=300, null=True)

    class Meta:
        indexes = [
            models.Index(fields=['handled', 'created'], name='mojo_handled_idx'),
            # models.Index(fields=['handled', 'created', 'issue'], name='paypal_issue_idx'),
        ]

    @classmethod
    def exist(cls, transaction_id):
        if cls.objects.filter(transaction_id=transaction_id).count() > 0:
            return True
        return False

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['transaction_id']
        if kwargs.get('issue'):
            fields.append('issue')
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_cases(cls):
        return cls.objects.filter(handled=False, issue__isnull=True, created__lt=timezone.now() - timedelta(seconds=30))[:10]

    @classmethod
    def get_first(cls):
        return cls.objects.filter(handled=False,
                                  # issue__isnull=False,
                                  created__lt=timezone.now() - timedelta(seconds=30))[:1]


class XenditPayment(ElsaModel):
    unique_fields = ['transaction_id']
    transaction_id = models.CharField(max_length=100, unique=True)
    issue = models.CharField(max_length=100, null=True)
    handled = models.BooleanField(default=False)
    voucher = models.CharField(max_length=300, null=True)

    class Meta:
        indexes = [
            models.Index(fields=['handled', 'created'], name='xendit_handled_idx'),
            # models.Index(fields=['handled', 'created', 'issue'], name='paypal_issue_idx'),
        ]

    @classmethod
    def exist(cls, transaction_id):
        if cls.objects.filter(transaction_id=transaction_id).count() > 0:
            return True
        return False

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['transaction_id']
        if kwargs.get('issue'):
            fields.append('issue')
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def get_cases(cls):
        return cls.objects.filter(handled=False, issue__isnull=True, created__lt=timezone.now() - timedelta(seconds=30))[:10]

    @classmethod
    def get_first(cls):
        return cls.objects.filter(handled=False,
                                  # issue__isnull=False,
                                  created__lt=timezone.now() - timedelta(seconds=30))[:1]


class CouponCodeFpt(models.Model):
    serial = models.CharField(max_length=60)
    code = models.CharField(max_length=60, unique=True)
    type_code = models.CharField(max_length=10, default='', null=True)
    flag = models.BooleanField(default=False)
    expired_date = models.DateTimeField()

    def __str__(self):
        return self.code

    class Meta:
        indexes = [
            models.Index(fields=['flag'], name='couponcodefpt_flag'),
        ]

    @classmethod
    def get_coupon_instance(cls):
        try:
            with transaction.atomic():
                coupon_instance = cls.objects.select_for_update(skip_locked=True).filter(flag=False).first()
                if coupon_instance:
                    coupon_instance.flag = True
                    coupon_instance.save()
                return coupon_instance
        except:
            return None


class ExternalVoucherTracking(models.Model):
    # Save redeem voucher failed job
    function = models.CharField(max_length=60)
    args = models.CharField(max_length=1000)
    kwargs = models.CharField(max_length=1000)
    flag = models.BooleanField(default=False)
    reason = models.CharField(max_length=100)
    provider = models.CharField(max_length=100, null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.function}(args={self.args}, kwargs={self.kwargs})'

    @classmethod
    def get_fail_cases(cls):
        return cls.objects.filter(flag=False)

    @classmethod
    def new(cls, function, args_dumped, kwarg_dumped, provider, reason=''):
        return cls.objects.create(function=function, args=args_dumped, kwargs=kwarg_dumped, reason=reason[:100], provider=str(provider)[:100])

class ZohoFailedConversion(models.Model):
    """Store failed Zoho convert_lead_to_deal attempts for retry via cron.
    Using TextField for args/kwargs to avoid size limits.
    """
    function = models.CharField(max_length=60)
    args = models.TextField()
    kwargs = models.TextField()
    flag = models.BooleanField(default=False)
    reason = models.CharField(max_length=255, null=True, blank=True)
    attempts = models.IntegerField(default=0)
    last_attempt = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.function}(args={self.args})"

    @classmethod
    def get_fail_cases(cls, limit=20):
        return cls.objects.filter(flag=False)[:limit]

    @classmethod
    def new(cls, function, args_dumped, kwarg_dumped, reason=''):
        return cls.objects.create(function=function, args=args_dumped, kwargs=kwarg_dumped, reason=str(reason)[:255])

    def mark_attempt(self, success=False, reason=''):
        self.attempts = self.attempts + 1
        self.last_attempt = timezone.now()
        if success:
            self.flag = True
        if reason:
            self.reason = str(reason)[:255]
        self.save()


class HubSpotForm(ElsaModel):
    unique_fields = ['submitted_at', 'email']
    submitted_at = models.DateTimeField()
    page_url = models.CharField(max_length=255, null=True, blank=True)
    form_guid = models.CharField(max_length=36)
    email = models.CharField(max_length=100)
    contact_id = models.IntegerField(null=True, blank=True)
    is_deal = models.BooleanField(default=False)
    is_write = models.BooleanField(default=False)

    @classmethod
    def new(cls, **kwargs):
        fields = [
            'submitted_at',
            'page_url',
            'form_guid',
            'email',
        ]
        return cls._new(fields, **kwargs)

    @classmethod
    def get_last_submitted_at(cls):
        return cls.objects.latest('submitted_at')

    @classmethod
    def update_contact_id(cls, email, contact_id):
        cls.objects.filter(email=email).update(contact_id=contact_id)

    @classmethod
    def convert_to_deal(cls, email, deals):
        qs = cls.objects.filter(email=email)
        row = qs.first()
        data = row.data
        data['deals'] = deals

        qs.update(is_deal=True)
        qs.update(data=data)


class HubSpotJob(models.Model):
    action_args = JSONField()
    action_flag = models.SmallIntegerField()
    action_time = models.DateTimeField()
    finished = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @classmethod
    def get_last_run(cls, action_flag):
        return cls.objects.filter(action_flag=action_flag).last()

    @classmethod
    def new(cls, action_args, action_flag, action_time):
        return cls.objects.create(action_args=action_args, action_flag=action_flag, action_time=action_time)
