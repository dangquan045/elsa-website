from django.contrib.postgres.fields import JSONField
from django.db import models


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