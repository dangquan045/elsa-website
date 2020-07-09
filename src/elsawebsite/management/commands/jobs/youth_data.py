from django.core.management import BaseCommand

from api.models import YouthUnionSchool, YouthUnionUniversity, YouthUnionStat


def func():
    School = YouthUnionSchool
    University = YouthUnionUniversity
    Stat = YouthUnionStat
    data = [
        # {
        #     'province_id': '',
        #     'district_id': '',
        #     'type': 'university',
        #     'name': 'Cao đẳng Việt Mỹ',
        #     'code': '475'
        # },
        # {
        #     'province_id': '12',
        #     'district_id': '12-01',
        #     'type': 'school',
        #     'name': 'Trường Phổ thông Dân Tộc Nội trú Thái Nguyên',
        #     'code': '100'
        # },
    ]
    universities = [
        'Đại học Hạ Long',
        'Học viện Cán bộ TP. Hồ Chí Minh',
        'Cao đẳng Bách Việt',
        'Cao đẳng Công nghệ thông tin TP. Hồ Chí Minh',
        'Cao đẳng Giao thông vận tải Tp. Hồ Chí Minh',
        'Cao đẳng Nghề Tp. Hồ Chí Minh',
        'Cao đẳng PHát Thanh truyền hình 2',
        'Cao đẳng Xây dựng Tp. Hồ Chí Minh',
        'Cao đẳng Viễn Đông',
        'Đại học Đại học Giao thông Vận tải - Phân hiệu tại Tp. Hồ Chí Minh',
        'Đại học Lao động xã Hội cơ sở 2 TP. Hồ Chí Minh',
        'Đại học Ngoại thương cơ sở 2 tại Tp. Hồ Chí Minh',
        'Đại học Sân khấu - Điển ảnh Tp. Hồ Chí Minh',
        'Học viện Hành chính cơ sở TP.Hồ Chí Minh',
        'Trung cấp Kinh tế - Kỹ thuật Nguyễn Hữu Cảnh'
    ]
    i = 475
    for item in universities:
        i += 1
        univer = University.objects.create(
            name=item,
            school_id=str(i)
        )
        stat = Stat.objects.create(
            name=item,
            _id=str(i),
            total=0,
            school_or_province='university'
        )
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
