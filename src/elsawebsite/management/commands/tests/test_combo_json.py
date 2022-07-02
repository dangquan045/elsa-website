from django.core.management.base import BaseCommand, CommandError

from combo.models import Combo


class Command(BaseCommand):
    help = 'Description: this is dummy job'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here to do job, print, debug
        combo = Combo.get_combo_by_id(1)
        print(combo.get_total_info())
