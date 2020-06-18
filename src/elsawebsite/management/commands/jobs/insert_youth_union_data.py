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

    def handle(self, *args, **options):
        university_id = 1
        with open('School list - University _ College - CAO ĐẲNG.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                name = row[1]
                school_id = str(university_id)
                university_id += 1
                try:
                    YouthUnionUniversity.objects.create(school_id=school_id, name=name)
                    YouthUnionStat.objects.create(
                        _id=school_id, name=name,
                        school_or_province ='university'
                    )
                except:
                    pass
        with open('School list - University _ College - TRƯỜNG ĐẠI HỌC.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                name = row[1]
                school_id = str(university_id)
                university_id += 1
                try:
                    YouthUnionUniversity.objects.create(school_id=school_id, name=name)
                    YouthUnionStat.objects.create(
                        _id=school_id, name=name,
                        school_or_province='university'
                    )
                except:
                    pass
        province_id = ''
        district_id = ''
        school_name = ''
        with open('School list - High schools - Total.csv', newline='') as csvfile:
            reader = csv.reader(csvfile, delimiter=',', quotechar='|')
            next(reader, None)
            for row in reader:
                if len(row) > 6:
                    if row[1] != province_id:
                        province_code = row[1]
                        province_id = province_code
                        province_name = row[2]
                        try:
                            YouthUnionProvince.objects.create(
                                province_id=province_id, code=province_code, name=province_name)
                            YouthUnionStat.objects.create(
                                _id=province_id, name=province_name,
                                school_or_province='province'
                            )
                        except:
                            pass
                    if len(row) > 6:
                        district_code = row[3]
                        if district_id != f'{province_id}-{district_code}':
                            district_id = f'{province_id}-{district_code}'
                            district_name = row[4]
                            try:
                                YouthUnionDistrict.objects.create(
                                    district_id=district_id,
                                    province_id=province_id,
                                    code=district_code,
                                    name=district_name
                                )
                                # YouthUnionStat.objects.create(
                                #     _id=district_id, name=district_name,
                                #     school_or_province='district'
                                # )
                            except:
                                pass
                        if len(row) > 6:
                            if school_name != row[6]:
                                school_code = row[5]
                                school_id = f'{district_id}-{school_code}'
                                school_name = row[6]
                                try:
                                    YouthUnionSchool.objects.create(
                                        school_id=school_id, name=school_name, code=school_code,
                                        province_id=province_id,
                                        district_id=district_id,
                                    )
                                    YouthUnionStat.objects.create(
                                        _id=school_id, name=school_name,
                                        school_or_province='school'
                                    )
                                except:
                                    pass
