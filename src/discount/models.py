import uuid
from datetime import datetime, timedelta

from django.contrib.postgres.fields import JSONField
from django.db.models import Q, F
from django.utils import timezone
from django.db import models, IntegrityError
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from .exception import *
SPECIAL_CODES = ['ELSAVIN', 'BELT', 'BE1Y', 'TCH1Y', 'TCHLT']  # TODO: bring this to database and load to redis
SPECIAL_PREFIX = 'E12A'


def validate_percent(value):
    if value < 0 or value > 100:
        raise ValidationError(
            f'{value} is not a valid percent number',
            params={'value': value},
        )


class DiscountCode(models.Model):
    """
    This model serving secondary discount code that can be used directly at payment step
    """
    code = models.CharField(max_length=20, primary_key=True)
    # YOU CAN SET ALLOW CURRENCIES (USING SPACE FOR MULTIPLE VALUES), FOR ALL CURRENCY, LEAVE IT NULL
    currency = models.CharField(max_length=100, default=None, null=True, blank=True)
    # YOU CAN SET ALLOW PREFIX (USING SPACE FOR MULTIPLE VALUES), FOR ALL PREFIX, LEAVE IT NULL
    # NOTE: PREFIX also be called as discount_code (the first discount_code that create base price on LP)
    prefix = models.CharField(max_length=200, default=None, null=True, blank=True)

    # YOU CAN SET ALLOW LEAD_SOURCE (USING SPACE FOR MULTIPLE VALUES), FOR ALL LEAD_SOURCE, LEAVE IT NULL
    lead_source = models.CharField(max_length=200, default=None, null=True, blank=True)

    one_month_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    three_month_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    six_months_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    one_year_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    lifetime_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    two_years_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)

    one_month_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    three_month_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    six_months_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    one_year_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lifetime_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    two_years_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    one_month_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)
    three_months_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)
    six_months_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)
    one_year_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)
    two_years_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)
    lifetime_bogo = models.CharField(max_length=100, default=None, null=True, blank=True)

    oxford_starter_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    oxford_elementary_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    oxford_pre_intermediate_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    oxford_intermediate_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    oxford_upper_intermediate_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    oxford_advanced_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent],
                                                  default=0)
    oxford_all_books_percent = models.DecimalField(max_digits=5, decimal_places=2,
                                                   validators=[validate_percent], default=0)

    oxford_starter_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_elementary_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_pre_intermediate_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_intermediate_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_upper_intermediate_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_advanced_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    oxford_all_books_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    book_3_lifetime_ready_ielts_hpc_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    book_4_lifetime_speaking_ielts_hpc_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    book_2_lifetime_toefl_hpc_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    book_1_lifetime_toeic_hpc_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    hpc_all_books_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)

    book_3_lifetime_ready_ielts_hpc_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    book_4_lifetime_speaking_ielts_hpc_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    book_2_lifetime_toefl_hpc_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    book_1_lifetime_toeic_hpc_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    hpc_all_books_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    combo_ielts_band_6_7_9_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)

    one_month_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    three_month_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    six_months_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    one_year_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    lifetime_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    two_years_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)

    one_month_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    three_month_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    six_months_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    one_year_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lifetime_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    two_years_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    one_month_premium_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    three_months_premium_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    one_year_premium_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    lifetime_membership_ai_role_play_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    lifetime_membership_combo_elsa_pro_ai_role_play_sa_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)
    lifetime_membership_premium_percent = models.DecimalField(max_digits=5, decimal_places=2, validators=[validate_percent], default=0)

    one_month_premium_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    three_months_premium_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    one_year_premium_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lifetime_membership_ai_role_play_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lifetime_membership_combo_elsa_pro_ai_role_play_sa_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    lifetime_membership_premium_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    combo_ielts_band_6_7_9_money = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # IF YOU WANT TO SET ALLOW METHODS (USING SPACE FOR MULTIPLE VALUES): USING FIELD allow_methods
    # IF YOU WANT TO SET NOT ALLOW METHODS (USING SPACE FOR MULTIPLE VALUES): USING FIELD not_allow_methods
    # SEE can_apply FUNCTION FOR LOGIC
    allow_methods = models.CharField(max_length=100, default=None, null=True, blank=True)
    not_allow_methods = models.CharField(max_length=100, default=None, null=True, blank=True)

    # Available number of code
    applied = models.IntegerField(default=0, null=True, blank=True)
    quantity = models.IntegerField(default=None, null=True, blank=True)
    unique = models.BooleanField(default=False, null=True, blank=True)
    is_base_price = models.BooleanField(default=False, null=True, blank=True)

    # Successful applying message
    message = models.CharField(max_length=300, default='Applied')

    effective = models.DateTimeField(default=timezone.now)
    expire = models.DateTimeField(default=timezone.now)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    def __repr__(self):
        return self.code

    def applying(self):
        self.applied += 1
        self.save()

    def is_unique(self):
        if self.unique:
            return True

    def using_base_price(self):
        if self.is_base_price:
            return True

    def is_available(self):
        if self.quantity is not None:
            if self.applied >= self.quantity:
                return False
        return True

    def can_apply(self, method):
        """

        :param method: 'payoo', 'momo', 'paypal', 'cod', 'bank', 'qr-code
        :return:
        """
        if self.allow_methods is not None and method not in self.allow_methods:
            raise NotAllowMethod(f'The discount code {self.code} not work for the method {method}')
        if self.not_allow_methods is not None and method and method in self.not_allow_methods:
            raise NotAllowMethod(f'The discount code {self.code} not work for the method {method}')
        return True

    def is_valid(self, prefix, currency, lead_source):
        if self.lead_source and lead_source not in self.lead_source:
            raise BadLeadSource(f'The discount code {self.code} not work for the lead_source {lead_source}')
        if self.prefix and prefix not in self.prefix:
            raise BadPrefix(f'The discount code {self.code} not work for the prefix {prefix}')
        if self.currency and currency not in self.currency:
            raise BadCurrency(f'The discount code {self.code} not work for the currency {currency}')
        if timezone.now() < self.effective or timezone.now() > self.expire:
            raise BadTiming(f'The discount code {self.code} not work for now')
        if not self.is_available():
            raise OutOfNumber(f'The discount code {self.code} is out of number')
        return self.message or 'Applied'

    def is_valid_silent(self, prefix, currency, lead_source, method=''):
        try:
            if method and not self.can_apply(method):
                return False
            return self.is_valid(prefix, currency, lead_source)
        except:
            return False

    def max_value(self):
        percent = max(self.one_year_percent, self.six_months_percent, self.three_month_percent, self.one_month_percent, self.lifetime_percent)
        money = max(self.one_year_money, self.six_months_money, self.three_month_money, self.one_month_money, self.lifetime_money)
        if percent:
            return f'{percent} %'
        else:
            format_money = money if money != int(money) else int(money)
            return f'{format_money:,} {self.currency}'

    @staticmethod
    def reduce_money(price, reduce_amount):
        # try:
        #     assert price >= reduce_amount >= 0
        # except AssertionError:
        #     raise BadDiscountReduceAmount(f'{reduce_amount} not in [0, {price}]')
        return max(price - float(reduce_amount), 0)

    @staticmethod
    def reduce_percent(price, percent):
        # try:
        #     assert 100.0 >= percent >= 0
        # except AssertionError:
        #     raise BadDiscountReducePercent(f'{percent} not in [0, 100]')
        return max((100.0 - percent) * price / 100, 0)

    def get_discount_mapping(self):
        return {
            'combo_ielts_band_6_7_9': [self.combo_ielts_band_6_7_9_percent, self.combo_ielts_band_6_7_9_money],
            # --------
            'one_month_credit_premium': [self.one_month_premium_percent, self.one_month_premium_money],
            'three_months_credit_premium': [self.three_months_premium_percent, self.three_months_premium_money],
            'one_year_credit_premium': [self.one_year_premium_percent, self.one_year_premium_money],
            'lifetime_membership_premium': [self.lifetime_membership_premium_percent, self.lifetime_membership_premium_money],
            'lifetime_membership_ai_role_play_sa': [self.lifetime_membership_ai_role_play_sa_percent, self.lifetime_membership_ai_role_play_sa_money],
            'lifetime_membership_combo_elsa_pro_ai_role_play_sa': [self.lifetime_membership_combo_elsa_pro_ai_role_play_sa_percent, self.lifetime_membership_combo_elsa_pro_ai_role_play_sa_money],
            # --------
            'one_year_credit_sa': [self.one_year_sa_percent, self.one_year_sa_money],
            'six_months_credit_sa': [self.six_months_sa_percent, self.six_months_sa_money],
            'three_months_credit_sa': [self.three_month_sa_percent, self.three_month_sa_money],
            'one_month_credit_sa': [self.one_month_sa_percent, self.one_month_sa_money],
            'lifetime_membership_sa': [self.lifetime_sa_percent, self.lifetime_sa_money],
            'two_years_credit_sa': [self.two_years_sa_percent, self.two_years_sa_money],
            # --------
            'one_year_credit': [self.one_year_percent, self.one_year_money],
            'six_months_credit': [self.six_months_percent, self.six_months_money],
            'three_months_credit': [self.three_month_percent, self.three_month_money],
            'one_month_credit': [self.one_month_percent, self.one_month_money],
            'lifetime_membership': [self.lifetime_percent, self.lifetime_money],
            'two_years_credit': [self.two_years_percent, self.two_years_money],
            # --------
            "oxford_starter": [self.oxford_starter_percent, self.oxford_starter_money],
            "oxford_elementary": [self.oxford_elementary_percent, self.oxford_elementary_money],
            "oxford_pre_intermediate": [self.oxford_pre_intermediate_percent, self.oxford_pre_intermediate_money],
            "oxford_intermediate": [self.oxford_intermediate_percent, self.oxford_intermediate_money],
            "oxford_upper_intermediate": [self.oxford_upper_intermediate_percent, self.oxford_upper_intermediate_money],
            "oxford_advanced": [self.oxford_advanced_percent, self.oxford_advanced_money],
            "oxford_all_books": [self.oxford_all_books_percent, self.oxford_all_books_money],
            # --------
            "book_3_lifetime_ready_ielts_hpc": [self.book_3_lifetime_ready_ielts_hpc_percent, self.book_3_lifetime_ready_ielts_hpc_money],
            "book_4_lifetime_speaking_ielts_hpc": [self.book_4_lifetime_speaking_ielts_hpc_percent, self.book_4_lifetime_speaking_ielts_hpc_money],
            "book_2_lifetime_toefl_hpc": [self.book_2_lifetime_toefl_hpc_percent, self.book_2_lifetime_toefl_hpc_money],
            "book_1_lifetime_toeic_hpc": [self.book_1_lifetime_toeic_hpc_percent, self.book_1_lifetime_toeic_hpc_money],
            "hpc_all_books": [self.hpc_all_books_percent, self.hpc_all_books_money],
        }

    def apply_discount(self, price, memberships):
        mapping = self.get_discount_mapping()
        if type(memberships) is str:
            _memberships = [memberships]
        else:
            _memberships = memberships
        return {
            **{
                key: min(self.reduce_percent(float(price), float(str(mapping[key][0]))), self.reduce_money(float(price), mapping[key][1]))
                for key in _memberships if key in mapping
            },
            **{
                key: float(price) for key in _memberships if key not in mapping
            }
        }

    def apply_discount_percent_only(self, price, memberships):
        mapping = self.get_discount_mapping()
        if type(memberships) is str:
            _memberships = [memberships]
        else:
            _memberships = memberships
        return {
            **{
                key: self.reduce_percent(float(price), float(str(mapping[key][0])))
                for key in _memberships if key in mapping
            },
            **{
                key: float(price) for key in _memberships if key not in mapping
            }
        }

    @classmethod
    def get(cls, code):
        try:
            # return cls.objects.get(code=code)
            return cls.objects.get(code__iexact=code)
        except cls.DoesNotExist:
            return None

    @classmethod
    def count_apply(cls, code):
        # cls.objects.filter(code=code).update(applied=F('applied') + 1)
        cls.objects.filter(code__iexact=code).update(applied=F('applied') + 1)


class UniqueDiscountCodeAbstract(models.Model):
    unique_code = models.CharField(max_length=40, primary_key=True)
    discount_code = models.CharField(max_length=20, null=True)
    input_code = models.CharField(max_length=40, null=True, blank=True)
    used = models.BooleanField(default=False)
    using = models.BooleanField(default=False)
    apply_times = models.IntegerField(default=0)
    flag = models.BooleanField(default=False)
    method = models.CharField(max_length=30, null=True)
    membership = models.CharField(max_length=250, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    prefix = models.CharField(max_length=200, null=True)
    lead_source = models.CharField(max_length=200, null=True)

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @classmethod
    def is_exist(cls, code):
        if cls.objects.filter(unique_code=str(code).lower()).count() > 0:
            return True
        return False

    @classmethod
    def clean_using_ten_mins(cls):
        # When user apply a unique discount code -> used=False, using=True so that code can not be used
        # until we update using=False after 10 minutes
        cls.objects.filter(~Q(method='bank'), ~Q(method='cod'), used=False, using=True,
                           last_modified__lt=timezone.now() - timedelta(minutes=10)).update(using=False)

    @classmethod
    def clean_using_three_days(cls):
        # for COD, Bank it take 3 day to have the result so the code is freeze for 3 days. Need to unfreezing
        # it (update using=False) so user can reused it
        cls.objects.filter(used=False, using=True,
                           last_modified__lt=timezone.now() - timedelta(days=3)).update(using=False)

    @classmethod
    def is_used(cls, code):
        used = cls.objects.filter(unique_code=str(code).lower(), used=False).count() == 0
        using = cls.objects.filter(unique_code=str(code).lower(), using=False).count() == 0
        # using = cls.objects.filter(unique_code=code, using=False, apply_times__lt=3).count() == 0
        return used, using

    @classmethod
    def get_dicount(cls, code):
        try:
            obj = cls.objects.filter(unique_code=str(code).lower()).get()
            used = obj.used
            using = obj.using
            discount_code = obj.discount_code
            return discount_code, used, using
        except cls.DoesNotExist:
            return None

    @classmethod
    def start_using(cls, code):
        cls.objects.filter(unique_code=str(code).lower(), using=False, apply_times__gt=1).update(using=True)
        cls.objects.filter(unique_code=str(code).lower(), apply_times__isnull=False).update(apply_times=F('apply_times') + 1)

    @classmethod
    def mark_used(cls, code, discount_code='', method='', membership='', price='', prefix='', lead_source=''):
        data = {}
        if discount_code:
            data['discount_code'] = discount_code
        if method:
            data['method'] = method
        if membership:
            data['membership'] = membership
        if price:
            data['price'] = price
        if prefix:
            data['prefix'] = prefix
        if lead_source:
            data['lead_source'] = lead_source

        cls.objects.filter(unique_code=str(code).lower(), used=False).update(used=True, **data)

    @classmethod
    def is_exist_discount_code(cls, code):
        if cls.objects.filter(discount_code__iexact=code).count() > 0:
            return True
        return False

    @classmethod
    def batch_new(cls, quantity=1, discount_code='', chunk_size=100):
        bulk = []
        unique_codes = []
        codes = []
        # if cls.is_exist_discount_code(discount_code):
        for i in range(int(quantity)):
            code_len = 6
            unique_code = str(uuid.uuid4()).replace('-', '')[:code_len].lower()
            while unique_code in unique_codes or cls.is_exist(unique_code):
                # code_len += 1
                unique_code = str(uuid.uuid4()).replace('-', '')[:code_len].lower()
            unique_codes.append(unique_code)

        for unique_code in unique_codes:
            if discount_code.startswith(SPECIAL_PREFIX):
                codes.append(f'{discount_code.upper()}{unique_code.upper()}')
            elif discount_code in SPECIAL_CODES:
                codes.append(f'{discount_code.upper()}{unique_code.upper()}')
            elif discount_code:
                codes.append(f'{discount_code.upper()}-{unique_code.upper()}')
            else:
                codes.append(unique_code.upper())
            if discount_code:
                obj = cls(unique_code=unique_code, discount_code=discount_code, input_code=codes[-1])
            else:
                obj = cls(unique_code=unique_code, input_code=codes[-1])
            bulk.append(obj)
            if len(bulk) >= chunk_size:
                cls.objects.bulk_create(bulk)
                bulk = []
        if len(bulk) > 0:
            cls.objects.bulk_create(bulk)
        return codes

    @staticmethod
    def split(price_reducing_second_code):
        _ = price_reducing_second_code.split('-')
        if len(_) == 2:
            return _[0], _[1].lower()

        if price_reducing_second_code.startswith(SPECIAL_PREFIX):
            _ = (price_reducing_second_code[:8], price_reducing_second_code[8:].lower())
            return _

        for code in SPECIAL_CODES:
            if price_reducing_second_code.startswith(code):
                _ = (code, price_reducing_second_code[len(code):].lower())
                return _
        return [price_reducing_second_code]


class UniqueDiscountCode(UniqueDiscountCodeAbstract):
    class Meta:
        indexes = [
            models.Index(fields=['used', 'using', 'last_modified'], name='unique_discount_code_idx'),
            models.Index(fields=['method', 'used', 'using', 'last_modified'], name='udc_method_idx')
        ]


class DiscountCodeRestriction(models.Model):
    code = models.CharField(max_length=20, unique=True)
    allow = JSONField(null=True)

    @classmethod
    def get(cls, code):
        try:
            return cls.objects.filter(code__iexact=code).get()
        except cls.DoesNotExist:
            return None


class PartnerDiscountCodeAbstract(models.Model):
    code = models.CharField(max_length=20, unique=True)
    user_id = models.CharField(max_length=100)

    used = models.BooleanField(default=False)
    using = models.BooleanField(default=False)
    apply_times = models.IntegerField(default=0)
    flag = models.BooleanField(default=False)

    # data json field

    created = models.DateTimeField(auto_now_add=True)
    last_modified = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def __repr__(self):
        return self.code

    @classmethod
    def new(cls, code, user_id):
        try:
            return cls.objects.create(code=str(code).lower(), user_id=user_id, using=True)
        except IntegrityError:
            return None

    @classmethod
    def get(cls, code):
        try:
            return cls.objects.get(code=str(code).lower())
        except cls.DoesNotExist:
            return None

    @classmethod
    def clean_using_ten_mins(cls):
        # When user apply a unique discount code -> used=False, using=True so that code can not be used
        # until we update using=False after 10 minutes
        _ = cls.objects.filter(used=False, using=True,
                               last_modified__lt=timezone.now() - timedelta(minutes=10))  # .update(using=False)
        _.delete()

    @classmethod
    def clean_used(cls):
        # move to historical table
        # _ = cls.objects.filter(used=True)
        # HistoryGotitDiscountCode.objects.bulk_create(_)
        # _.delete()
        pass

    @classmethod
    def clean_using_three_days(cls):
        # for COD, Bank it take 3 day to have the result so the code is freeze for 3 days. Need to unfreezing
        # it (update using=False) so user can reused it
        cls.objects.filter(used=False, using=True,
                           last_modified__lt=timezone.now() - timedelta(days=3)).update(using=False)

    @classmethod
    def is_used(cls, code):
        used = cls.objects.filter(code=str(code).lower(), used=False).count() > 0
        using = cls.objects.filter(code=str(code).lower(), using=False).count() > 0
        # using = cls.objects.filter(unique_code=code, using=False, apply_times__lt=3).count() == 0
        return used, using

    @classmethod
    def start_using(cls, code):
        cls.objects.filter(code=str(code).lower(), using=False, apply_times__gt=1).update(using=True)
        cls.objects.filter(code=str(code).lower(), apply_times__isnull=False).update(
            apply_times=F('apply_times') + 1)

    @classmethod
    def mark_used(cls, code):
        cls.objects.filter(code=str(code).lower(), used=False).update(used=True)

    @classmethod
    def is_exist_discount_code(cls, code):
        if cls.objects.filter(code=str(code).lower()).count() > 0:
            return True
        return False


class GotitDiscountCode(PartnerDiscountCodeAbstract):
    class Meta:
        indexes = [
            # for clean using code
            models.Index(fields=['used', 'using', 'last_modified'], name='gotit_discount_code_idx'),
        ]


class SodexotDiscountCode(PartnerDiscountCodeAbstract):
    class Meta:
        indexes = [
            # for clean using code
            models.Index(fields=['used', 'using', 'last_modified'], name='sodexo_discount_code_idx'),
        ]
