import hubspot
from hubspot.crm.companies import (
    PublicObjectSearchRequest,
    Filter,
    FilterGroup,
    SimplePublicObject,
    SimplePublicObjectInput,
)

from hubspot.crm import ObjectType, AssociationType
from hubspot.crm.associations import (
    BatchInputPublicObjectId,
    BatchInputPublicAssociation,
    PublicAssociation,
    PublicObjectId,
)

from third_parties.hubspot_tool.exceptions import (
    HubSpotException,
    MissingConfiguration,
    DuplicateDataError,
)
from third_parties.hubspot_tool.settings import HUBSPOT_API_KEY


class HubSpotTool:

    client: hubspot.Client

    def __init__(self):
        if not HUBSPOT_API_KEY:
            raise MissingConfiguration("Missing HUBSPOT_API_KEY configuration")
        self.client = hubspot.Client.create(
            api_key=HUBSPOT_API_KEY
        )

    def search_by_company_name(self, company_name: str) -> list:
        if not company_name:
            raise ValueError("company_name cannot be None")
        filter_name = Filter(property_name="name", operator="EQ", value=company_name,)
        filter_group = FilterGroup(filters=[filter_name])
        search_request = PublicObjectSearchRequest(
            filter_groups=[filter_group],
            sorts=[{"propertyName": "createdate", "direction": "DESCENDING",}]
        )

        companies_page = self.client.crm.companies.search_api.do_search(
            public_object_search_request=search_request
        )
        return companies_page.results

    def search_by_contact_email(self, email: str) -> list:
        if not email:
            raise ValueError("email cannot be None")
        filter_email = Filter(property_name="email", operator="EQ", value=email,)
        filter_group = FilterGroup(filters=[filter_email])
        search_request = PublicObjectSearchRequest(
            filter_groups=[filter_group],
            sorts=[{"propertyName": "createdate", "direction": "DESCENDING",}]
        )

        contact_page = self.client.crm.contacts.search_api.do_search(
            public_object_search_request=search_request
        )
        return contact_page.results

    def create_new_company_and_contact(
        self, company_name: str, client_email: str,
        client_full_name: str,
        client_phone_number: str,
        job_title: str,
        message: str,
        ads_kwargs: dict,
        contact_kwargs: dict,
    ):
        if not company_name or not client_email:
            raise ValueError("company_name and client_email cannot be None")

        companies = self.search_by_company_name(company_name)
        if len(companies) > 0:
            raise DuplicateDataError("Duplicate company with name: {}".format(company_name))

        # Create company
        company = self.client.crm.companies.basic_api.create(
            simple_public_object_input={
                "properties": {
                    "name": company_name,
                    "lifecyclestage": "marketingqualifiedlead",
                    "lead_source": "Website / Landing page",
                    **ads_kwargs,
                }
            }
        )

        contacts = self.search_by_contact_email(client_email)
        if len(contacts) == 0:
            first_name = None
            last_name = None
            if client_full_name:
                split_names = client_full_name.strip().split(' ', 1)
                first_name = split_names[0]
                if len(split_names) > 1:
                    last_name = split_names[1]

            # Create contact
            contact = self.client.crm.contacts.basic_api.create(
                simple_public_object_input={
                    "properties": {
                        "email": client_email,
                        "firstname": first_name,
                        "lastname": last_name,
                        "mobilephone": client_phone_number,
                        "jobtitle": job_title,
                        "message": message,
                        **contact_kwargs
                    }
                }
            )
        else:
            contact = contacts[0]

        # Associate company and contact
        association = PublicAssociation(
            _from=PublicObjectId(id=company.id),
            to=PublicObjectId(id=contact.id),
            type=AssociationType.COMPANY_TO_CONTACT,
        )
        batch_input_public_association = BatchInputPublicAssociation(inputs=[association])
        self.client.crm.associations.batch_api.create(
            ObjectType.COMPANIES,
            ObjectType.CONTACTS,
            batch_input_public_association=batch_input_public_association,
        )
        return company

