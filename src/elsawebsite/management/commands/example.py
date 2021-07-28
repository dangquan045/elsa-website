from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Description: this is dummy job'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here to do job, print, debug
        pass
