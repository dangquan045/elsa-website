from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError

from api.models import TrackingLeadSource


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        _ = TrackingLeadSource.get_tracking('3360854000096998067')
        transaction_time = (_.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S")
        print(transaction_time)
