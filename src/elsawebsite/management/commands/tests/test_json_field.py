from django.core.management.base import BaseCommand, CommandError

from influencers.models import MembershipPrice


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        obj = MembershipPrice.objects.all().first()
        print(obj.data.get('key1'))
