from django.test import TestCase

from configuration.models import AdminIp


class AccountTestCase(TestCase):

    def setUp(self):
        """print_my_name"""
        AdminIp.objects(
            ip="42.115.19.116", who="hung.vu@elsanow.io"
        ).save()
        pass

    def test_get_all(self):
        _all = AdminIp.get_all()
        assert len(_all) == 1
        assert _all[0] == "42.115.19.116"
        self.assertIn("42.115.19.116", _all)

    def test_empty(self):
        AdminIp.objects.all().delete()
        _all = AdminIp.get_all()
        assert len(_all) == 0