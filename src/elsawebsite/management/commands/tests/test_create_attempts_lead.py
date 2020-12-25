from django.core.management.base import BaseCommand
from elsawebsite.utils import zoho


class Command(BaseCommand):
    help = "Create new crm lead"

    def handle(self, *args, **options):
        last_name = "Tomia Test"
        phone = "0985716721"
        email = "tomia@elsanow.io"
        membership = "lifetime_membership"
        Amount = "1995000"
        lead_source = "LP18"
        crm_id = zoho.create_lead_crm(last_name, phone, email, lead_source, membership, Amount)
        print(crm_id)
