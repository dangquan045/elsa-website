from django.core.management.base import BaseCommand, CommandError

from api.views import VipWaittingList
from elsawebsite.utils.branchio import CreateReferralLink, ReadLink


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        link = CreateReferralLink('khoa@elsanow.io', 'VIPEvent_2020_khoa@elsanow.io',
                                  'VIPEvent_2020', 'vipevent',
                                  og={
                                      'description': "ELSA is the world's best way to improve your English speaking skills. Pronounce English like an American through real-world conversations on ELSA.",
                                      'image_url': 'https://elsaspeak.com/assets/img/backgrounds/facebook_banner-01.png',
                                      'title': "ELSA - Speak English fluently, easily, confidently",
                                  },
                                  desktop_url='https://elsaspeak.com/vip'
                                  ).link
        print(link)
        # print(ReadLink(link).call_branch_io())
        # print(VipWaittingList().get_invite_number('VIPEvent_2020_khoa@elsanow.io'))
