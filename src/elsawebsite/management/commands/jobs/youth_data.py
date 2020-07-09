from django.core.management import BaseCommand

from api.models import YouthUnionSchool, YouthUnionUniversity, YouthUnionStat


def func():
    School = YouthUnionSchool
    University = YouthUnionUniversity
    Stat = YouthUnionStat
    data = [
        {
            'province_id': '',
            'district_id': '',
            'type': 'university',
            'name': 'Cao đẳng Việt Mỹ',
            'code': '475'
        },
        # {
        #     'province_id': '12',
        #     'district_id': '12-01',
        #     'type': 'school',
        #     'name': 'Trường Phổ thông Dân Tộc Nội trú Thái Nguyên',
        #     'code': '100'
        # },
    ]
    for item in data:
        if item['type'] == 'school':
            school = School.objects.create(
                province_id=item['province_id'],
                district_id=item['district_id'],
                code=item['code'],
                name=item['name'],
                school_id=f"{item['district_id']}-{item['code']}"
            )
            stat = Stat.objects.create(
                name=item['name'],
                _id=f"{item['district_id']}-{item['code']}",
                total=0,
                school_or_province='school'
            )
        elif item['type'] == 'university':
            univer = University.objects.create(
                name=item['name'],
                school_id=item['code']
            )
            stat = Stat.objects.create(
                name=item['name'],
                _id=item['code'],
                total=0,
                school_or_province='university'
            )


class Command(BaseCommand):
    help = ''

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        func()
