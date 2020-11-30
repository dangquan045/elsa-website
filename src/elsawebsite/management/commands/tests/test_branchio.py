from django.core.management.base import BaseCommand, CommandError

from api.views import VipWaittingList
from elsawebsite.utils.branchio import CreateReferralLink, ReadLink


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        # link = CreateReferralLink('VIPEvent2020_khoa@elsanow.io').link
        # print(link)
        # print(ReadLink(link).call_branch_io())
        print(VipWaittingList().get_invite_number('VIPEvent_2020_khoa@elsanow.io'))
