import logging
import csv
from django.core.management.base import BaseCommand, CommandError

from api.models import YouthUnionUniversity, YouthUnionProvince, YouthUnionDistrict, YouthUnionSchool, YouthUnionStat
from elsawebsite.baseviews import BaseView, BasePaymentView
from elsawebsite.utils import PayooTweak


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def normalize(s):
        while s[0] in ['"', ' ', "'"]:
            s = s[1:]
        while s[-1] in ['"', ' ', "'"]:
            s = s[:-1]
        return s

    def handle(self, *args, **options):
        university_id = 1
        YouthUnionUniversity.objects.all().delete()
        YouthUnionSchool.objects.all().delete()
        YouthUnionStat.objects.all().delete()
        YouthUnionProvince.objects.all().delete()
        YouthUnionDistrict.objects.all().delete()
        with open('School list - University _ College - CAO ĐẲNG.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                name = self.normalize(row[1])
                school_id = str(university_id)
                university_id += 1
                try:
                    YouthUnionUniversity.objects.update_or_create(school_id=school_id, name=name)
                    YouthUnionStat.objects.update_or_create(
                        _id=school_id, name=name,
                        school_or_province='university'
                    )
                except Exception as e:
                    print(str(e))
        with open('School list - University _ College - TRƯỜNG ĐẠI HỌC.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                name = self.normalize(row[1])
                school_id = str(university_id)
                university_id += 1
                try:
                    YouthUnionUniversity.objects.update_or_create(school_id=school_id, name=name)
                    YouthUnionStat.objects.update_or_create(
                        _id=school_id, name=name,
                        school_or_province='university'
                    )
                except Exception as e:
                    print(str(e))
        province_id = ''
        district_id = ''
        school_id = ''
        with open('School list - High schools - Total.tsv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter='\t', quotechar='|')
            next(reader, None)
            i = 1
            for row in reader:
                # print(i)
                if len(row) > 6:
                    if row[1] != province_id:
                        province_code = row[1]
                        province_id = province_code
                        province_name = self.normalize(row[2])
                        try:
                            YouthUnionProvince.objects.update_or_create(
                                province_id=province_id, code=province_code, name=province_name)
                            YouthUnionStat.objects.update_or_create(
                                _id=province_id, name=province_name,
                                school_or_province='province'
                            )
                        except Exception as e:
                            print(str(e))
                            pass
                    district_code = row[3]
                    if district_id != f'{province_id}-{district_code}':
                        district_id = f'{province_id}-{district_code}'
                        district_name = self.normalize(row[4])
                        try:
                            YouthUnionDistrict.objects.update_or_create(
                                district_id=district_id,
                                province_id=province_id,
                                code=district_code,
                                name=district_name
                            )
                        except Exception as e:
                            print(str(e))
                            pass
                    school_code = row[5]
                    if school_id != f'{district_id}-{school_code}':
                        school_id = f'{district_id}-{school_code}'
                        school_name = self.normalize(row[6])
                        try:
                            YouthUnionSchool.objects.update_or_create(
                                school_id=school_id, name=school_name, code=school_code,
                                province_id=province_id,
                                district_id=district_id,
                            )
                            YouthUnionStat.objects.update_or_create(
                                _id=school_id, name=school_name,
                                school_or_province='school'
                            )
                        except Exception as e:
                            print(str(e))
                            pass
                else:
                    print(list(row))
                i += 1
