import json
import re
import uuid
from datetime import timedelta

from django.contrib.postgres.fields import JSONField
from django.db import models, IntegrityError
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
    voucher_type = models.CharField(max_length=2)
    voucher = models.CharField(max_length=30)
    membership = models.CharField(max_length=30)
    prefix = models.CharField(max_length=20)
    price = models.FloatField()
    flag = models.BooleanField(default=False)

    email = models.CharField(max_length=100, null=True, blank=True)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'{self.voucher}'

    @classmethod
    def get(cls, prefix, membership, price):
        return cls.objects.filter(prefix=prefix, membership=membership,
                                  price__lte=price * 1.1,
                                  price__gte=price * 0.9,
                                  flag=False)

    @classmethod
    def new(cls, voucher_type, voucher, membership, prefix, price):
        return cls.objects.create(voucher_type=voucher_type, voucher=voucher,
                                  membership=membership, prefix=prefix, price=price)

    @classmethod
    def update_email(cls, voucher, email):
        cls.objects.filter(voucher=voucher).update(email=email, flag=True)


class CodID(models.Model):
    id = models.CharField(max_length=36, primary_key=True)
    voucher_code = models.CharField(max_length=24, null=True, blank=True)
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
        except IntegrityError:
            return None


class FreeVoucherO(models.Model):
    sms_prefix = 'covid'
    sms_code = models.CharField(max_length=16, primary_key=True)
    sms_number = models.CharField(max_length=8, null=True, blank=True)
    phone = models.CharField(max_length=20)
    email = models.CharField(max_length=200, null=True, blank=True)
    name = models.CharField(max_length=200, null=True, blank=True)
    voucher = models.CharField(max_length=200, null=True, blank=True)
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
    plugin = models.CharField(max_length=300, null=True, blank=True)
    CRMID = models.CharField(max_length=200, null=True)

    def __str__(self):
        return self.messenger_user_id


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


class Youth(models.Model):
    email = models.CharField(max_length=200, null=True, blank=True)
    external_id = models.CharField(max_length=200, primary_key=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    name = models.CharField(max_length=200, null=True, blank=True)
    score = models.FloatField(default=0)
    tested = models.BooleanField(default=False)
    dob = models.CharField(max_length=20, null=True, blank=True)
    province_id = models.CharField(max_length=5)
    school_id = models.CharField(max_length=18, null=True, blank=True)
    district = models.CharField(max_length=100, null=True, blank=True)
    school = models.CharField(max_length=200, null=True, blank=True)
    is_new_user = models.BooleanField(default=False)
    json_data = JSONField(null=True, blank=True)
    score_detail = JSONField(null=True, blank=True)
    pupil_or_student = models.CharField(max_length=20)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, data):
        fields = ['name', 'phone', 'province_id', 'district',
                  'dob', 'school_id', 'pupil_or_student',
                  'email', 'external_id', 'is_new_user']
        model_data = {key: data.get(key, '') for key in fields}
        try:
            return cls.objects.get(external_id=data['external_id'])
        except cls.DoesNotExist:
            return cls.objects.create(**model_data)


class YouthNotRegister(models.Model):
    external_id = models.CharField(max_length=200, unique=True)
    score = models.FloatField(default=0)
    score_detail = JSONField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)


class YouthUnionStat(models.Model):
    name = models.CharField(max_length=200)
    _id = models.CharField(max_length=15, null=True, blank=True)
    school_or_province = models.CharField(max_length=20)
    total = models.IntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=['_id', 'school_or_province'], name='youth_stat_idx'),
        ]


class YouthUnionUniversity(models.Model):
    school_id = models.CharField(primary_key=True, max_length=5)
    name = models.CharField(max_length=200)


class YouthUnionProvince(models.Model):
    # province_id = code
    province_id = models.CharField(primary_key=True, max_length=5)
    code = models.CharField(max_length=5)
    name = models.CharField(max_length=200)


class YouthUnionDistrict(models.Model):
    # district_id = f'{province_id}-{code}'
    district_id = models.CharField(primary_key=True, max_length=5)
    province_id = models.CharField(max_length=5)
    code = models.CharField(max_length=5)
    name = models.CharField(max_length=200)


class YouthUnionSchool(models.Model):
    # school_id = f'{district_id}-{code}'
    school_id = models.CharField(primary_key=True, max_length=18)
    province_id = models.CharField(max_length=5)
    district_id = models.CharField(max_length=5)
    code = models.CharField(max_length=5)
    name = models.CharField(max_length=200)


class AssessmentTestUser(models.Model):
    client_id = models.CharField(unique=True, max_length=36)
    cookie_id = models.CharField(null=True, max_length=36)
    elsa_id = models.CharField(null=True, max_length=36)
    crm_id = models.CharField(null=True, max_length=36)
    user_agent = models.CharField(null=True, max_length=300)
    user_info = JSONField(null=True)
    campaign_info = JSONField(null=True)
    payment_info = JSONField(null=True)
    extra_info = JSONField(null=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'cookie_id', 'user_agent', 'user_info',
                  'campaign_info', 'extra_info', 'elsa_id', 'crm_id']
        model_data = {key: data.get(key, '') for key in fields}
        model_data['user_agent'] = model_data['user_agent'][:300]
        return cls.objects.create(**model_data)

    @classmethod
    def update_or_create(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'cookie_id', 'user_agent', 'user_info',
                  'campaign_info', 'extra_info', 'elsa_id', 'crm_id']
        model_data = {key: data.get(key, '') for key in fields}
        model_data['user_agent'] = model_data['user_agent'][:300]
        return cls.objects.update_or_create(defaults=model_data, client_id=data.get('client_id'))


class AssessmentTestAction(models.Model):
    client_id = models.CharField(max_length=36)
    test_id = models.CharField(null=True, max_length=36)
    sentence_id = models.CharField(null=True, max_length=36)
    sentence = models.CharField(null=True, max_length=360)
    score = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    score_detail = JSONField(null=True)
    action = models.CharField(null=True, max_length=10)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    @classmethod
    def new(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'test_id', 'sentence_id', 'sentence',
                  'score', 'score_detail', 'action']
        model_data = {key: data.get(key, '') for key in fields}
        return cls.objects.create(**model_data)

    @classmethod
    def update_or_create(cls, data):
        if not data.get('client_id'):
            raise ValueError('missing client id')
        fields = ['client_id', 'test_id', 'sentence_id', 'sentence',
                  'score', 'score_detail', 'action']
        unique_fields = ['client_id', 'test_id', 'sentence_id']
        model_data = {key: data.get(key, '') for key in fields}
        unique_data = {key: data.get(key, '') for key in unique_fields}
        return cls.objects.update_or_create(defaults=model_data, **unique_data)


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
            if not kwargs.get(field):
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
            if not kwargs.get(field):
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
    unique_fields = ['url']
    url = models.CharField(max_length=500, unique=True)
    email = models.CharField(max_length=160, null=True)
    tx = models.CharField(max_length=160, null=True)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['url', 'email', 'tx']
        return cls._get_or_create(fields, **kwargs)


class TrackingLeadSource(ElsaModel):
    unique_fields = ['crm_id']
    crm_id = models.CharField(max_length=160)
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
    def new(cls, **kwargs):
        fields = ['crm_id', 'web_tracking_lead_source']
        return cls._new(fields, **kwargs)

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['crm_id', 'web_tracking_lead_source']
        return cls._get_or_create(fields, **kwargs)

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
    voucher = models.CharField(max_length=60)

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
    membership = models.CharField(max_length=30)
    sms_number = models.CharField(max_length=8)
    voucher = models.CharField(max_length=60, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=['phone', 'campaign', 'membership'], name='phone_free_idx')
        ]

    @classmethod
    def get_voucher(cls, phone, campaign, membership):
        try:
            voucher = cls.objects.get(phone=phone, campaign=campaign, membership=membership).voucher
            if voucher:
                return voucher.split(',')
            else:
                return []
        except cls.DoesNotExist:
            return ''

    @classmethod
    def get_sms_number(cls, phone, campaign, membership):
        try:
            return cls.objects.get(phone=phone, campaign=campaign, membership=membership).sms_number
        except cls.DoesNotExist:
            return ''

    @classmethod
    def new(cls, **kwargs):
        fields = ['phone', 'campaign', 'membership', 'sms_number', 'voucher']
        return cls._new(fields, **kwargs)

    @classmethod
    def save_voucher(cls, **kwargs):
        fields = ['phone', 'campaign', 'membership', 'voucher']
        return cls._update_or_create(fields, **kwargs)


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
    def new(cls, function, args_dumped, kwarg_dumped, reason=''):
        try:
            web_tracking_lead_source = str(json.loads(args_dumped)[0])[:100]
            crm_id = str(json.loads(args_dumped)[1])[:100]
        except:
            web_tracking_lead_source = ''
            crm_id = ''
        return cls.objects.create(function=function, args=args_dumped, kwargs=kwarg_dumped, reason=reason,
                                  tracking=web_tracking_lead_source, crm_id=crm_id)


class OrderVAT(ElsaModel):
    unique_fields = ['order_id']
    crm_id = models.CharField(max_length=160)
    number = models.CharField(max_length=100)
    company = models.CharField(max_length=160)
    name = models.CharField(max_length=160, null=True)
    address = models.CharField(max_length=255)
    email = models.CharField(max_length=160)
    is_tracked = models.BooleanField(default=False)

    @classmethod
    def new(cls, **kwargs):
        fields = ['number', 'company', 'name', 'address', 'email', 'crm_id']
        return cls._new(fields, **kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        try:
            return cls.objects.update_or_create(defaults=kwargs, crm_id=kwargs.get('crm_id', ''))
        except IntegrityError:
            return None

    @classmethod
    def get(cls, crm_id):
        try:
            return cls.objects.get(crm_id=crm_id)
        except cls.DoesNotExist:
            return None


class Subscription(ElsaModel):
    crm_id = models.CharField(max_length=160)
    voucher_code = models.CharField(max_length=24, null=True, blank=True)
    email = models.CharField(max_length=200, null=True, blank=True)
    reason = models.TextField(null=True, blank=True)
    is_success = models.BooleanField(default=False)
    membership = models.CharField(max_length=30, null=True, blank=True)

    @classmethod
    def new(cls, **kwargs):
        fields = ['email', 'membership', 'crm_id']
        return cls._new(fields, **kwargs)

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
