from api.models import Youth
from zohoelsa.models import LeadsGlobal

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # YouthRegistrationApi().form_check(data)
        # print(data)
        # Youth.new(data)
        crm_id= "NONZOHO-c1f763cf-81a6-45d1-a98d-e49c30e89a44"
        utm_medium_data = ''
        lead_by_crm = LeadsGlobal.objects.filter(crm_id=crm_id).get()
        if lead_by_crm and lead_by_crm.data:
            utm_medium_data = lead_by_crm.data['utm_medium']
        print('=data1212', utm_medium_data)
        # print('=data', data['utm_medium'])
        pass
