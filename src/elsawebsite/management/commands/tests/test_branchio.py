import os

from django.core.management.base import BaseCommand, CommandError

# from api.views import VipWaittingList
from elsawebsite.utils.branchio import CreateReferralLink, ReadLink, CreateLink
# Branch io credentials

os.environ.setdefault("BRANCHIO_DOMAIN", "https://api2.branch.io")
os.environ.setdefault("BRANCH_IO_KEY", "key_test_ihvsWUlPDLm53I8LJvfH6niaEwaYUSAp")
os.environ.setdefault(
    "BRANCHIO_REDIRECT_URL", "https://elsaspeak.com/en/elsa-social"
)
BRANCHIO_DOMAIN = os.environ.get("BRANCHIO_DOMAIN")
BRANCHIO_KEY = os.environ.get("BRANCH_IO_KEY")
BRANCHIO_REDIRECT_URL = os.environ.get("BRANCHIO_REDIRECT_URL")


class CreateReferralLink2(CreateLink):
    def __init__(self, campaign, feature, og={}):
        self.campaign = campaign
        self.feature = feature
        self.og = og
        super().__init__()

    @property
    def body(self):
        data = {
            "branch_key": BRANCHIO_KEY,
            "feature": self.feature,
            "channel": "web",
            "campaign": self.campaign,
            "data": {
                "$og_title": self.og['title'],
                "$og_image_url": self.og['image_url'],
                "$og_description": self.og['description'],
                "$desktop_url": BRANCHIO_REDIRECT_URL,
                "action": "goto",
                "location": "elsa_social",
                "elsa_social_id": "625e77e80e059cbc9ed57c32",
                "$fallback_url": BRANCHIO_REDIRECT_URL,
                "$ios_url": BRANCHIO_REDIRECT_URL,
                "$android_url": BRANCHIO_REDIRECT_URL,
            },
            "action": "goto",
            "location": "elsa_social",
            "elsa_social_id": "625e77e80e059cbc9ed57c32"
        }
        return data


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        link = CreateReferralLink2('Webinar', 'ELSA Social',
                                  og={
                                      'description': "ELSA is the world's best way to improve your English speaking skills. Pronounce English like an American through real-world conversations on ELSA.",
                                      'image_url': 'https://elsaspeak.com/assets/img/backgrounds/facebook_banner-01.png',
                                      'title': "ELSA - Speak English fluently, easily, confidently",
                                  }).link
        print(link)
        # print(ReadLink(link).call_branch_io())
        # print(VipWaittingList().get_invite_number('VIPEvent_2020_khoa@elsanow.io'))
