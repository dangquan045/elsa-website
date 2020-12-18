from django.core.management.base import BaseCommand, CommandError

from api.views import FPTGetCode


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        FPTGetCode().deal_cod_close_won('3360854000103241025')
        pass
