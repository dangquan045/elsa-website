from django.core.management.base import BaseCommand, CommandError

from third_parties.hubspot_tool import HubSpotTool


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # Create company
        company = HubSpotTool().client.crm.companies.basic_api.create(
            simple_public_object_input={
                "properties": {
                    "name": 'hung test 4',
                    "lifecyclestage": "marketingqualifiedlead",
                    "lead_source": "Website / Landing page",
                    "utm_source": "utm_source",
                    "utm_medium": "utm_medium",
                    "utm_campaign": "utm_campaign",
                    "utm_content": "utm_content",
                    "utm_term": "utm_term"
                }
            }
        )
        print(company.id)
        pass
