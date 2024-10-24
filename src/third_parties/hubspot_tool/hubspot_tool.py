from hubspot import HubSpot
import logging
from hubspot.crm.companies import (
    PublicObjectSearchRequest,
    Filter,
    FilterGroup,
    SimplePublicObject,
    SimplePublicObjectInputForCreate as SimplePublicObjectInputForCreateCompany,
)

from hubspot.crm.contacts import SimplePublicObjectInputForCreate as SimplePublicObjectInputForCreateContact

from hubspot.crm import ObjectType, AssociationType
from hubspot.crm.associations import (
    BatchInputPublicObjectId,
    BatchInputPublicAssociation,
    PublicAssociation,
    PublicObjectId,
)

from .exceptions import (
    HubSpotException,
    MissingConfiguration,
    DuplicateDataError,
)
from .settings import HUBSPOT_API_KEY, HUBSPOT_ACCESS_TOKEN
logger = logging.getLogger(__name__)


class HubSpotTool:

    def __init__(self):
        if not HUBSPOT_ACCESS_TOKEN:
            raise MissingConfiguration("Missing HUBSPOT_ACCESS_TOKEN configuration")
        self.client = HubSpot(
            api_key=HUBSPOT_API_KEY,
            access_token=HUBSPOT_ACCESS_TOKEN,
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

    def search_by_contact_phone(self, phone_number: str) -> list:
        if not phone_number:
            raise ValueError("phone number cannot be None")
        filter_phone = Filter(property_name="phone", operator="EQ", value=phone_number, )
        filter_group = FilterGroup(filters=[filter_phone])
        search_request = PublicObjectSearchRequest(
            filter_groups=[filter_group],
            sorts=[{"propertyName": "createdate", "direction": "DESCENDING", }]
        )

        contact_page = self.client.crm.contacts.search_api.do_search(
            public_object_search_request=search_request
        )
        return contact_page.results

    def get_contact_id(self, email: str, phone_number: str):
        contact_obj = self.search_by_contact_email(email=email)
        if contact_obj:
            contact_id = contact_obj[0].to_dict().get("id")
            return contact_id
        else:
            contact_obj = self.search_by_contact_phone(phone_number=phone_number)
            if contact_obj:
                contact_id = contact_obj[0].to_dict().get("id")
                return contact_id
            else:
                return None

    def create_new_company_and_contact(
            self, company_name: str, client_email: str,
            client_full_name: str,
            client_phone_number: str,
            job_title: str,
            message: str,
            ads_kwargs: dict,
            company_kwargs: dict,
            contact_kwargs: dict,
            cross_object: dict,
    ):
        if not company_name or not client_email:
            raise ValueError("company_name and client_email cannot be None")

        # companies = self.search_by_company_name(company_name)
        # if len(companies) > 0:
        #     raise DuplicateDataError("Duplicate company with name: {}".format(company_name))

        # Create company
        logger.info(f"Create new Hubspot company: email: {client_email}, phone: {client_phone_number},"
                    f"{ads_kwargs}, {cross_object}")
        simple_public_object_input_for_create_company = SimplePublicObjectInputForCreateCompany(
                properties = {
                    "name": company_name,
                    "lifecyclestage": "marketingqualifiedlead",
                    **company_kwargs,
                    **ads_kwargs,
                    **cross_object,
                }
        )
        company = self.client.crm.companies.basic_api.create(
            simple_public_object_input_for_create = simple_public_object_input_for_create_company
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
            logger.info(f"Create new Hubspot contact: email: {client_email}, phone: {client_phone_number},"
                        f"{ads_kwargs}, {cross_object}")
            simple_public_object_input_for_create_contact = SimplePublicObjectInputForCreateContact(
                properties = {
                        "email": client_email,
                        "firstname": first_name,
                        "lastname": last_name,
                        "mobilephone": client_phone_number,
                        "phone": client_phone_number,
                        "jobtitle": job_title,
                        "message": message,
                        # "number_of_employees": company_kwargs.get("company_size", 0),
                        **contact_kwargs,
                        **ads_kwargs,
                        **cross_object,
                    }
            )
            contact = self.client.crm.contacts.basic_api.create(
                simple_public_object_input_for_create = simple_public_object_input_for_create_contact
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


def lead_source_mapper(o: str):
    _map = {
        "Biz dev email": "Biz dev email",
        "Channel Partners": "Channel Partners",
        "Event": "Event",
        "Hotline/inbox": "VN_Call center",
        "IELTS 9": "IELTS 9",
        "Internal / ELSAN": "Vu Van",
        "Landing pages": "Website / Landing page",
        "Outreach search (Liz)": "Outreach search (Liz)",
        "Performance Marketing": "GoogleSEM",
        "PR articles": "PR articles",
        "Referral": "Referral",
        "Telesales": "Telesales",
        "Your network / research": "Your network / market research",
        "ZoomInfo": "Contact data provider (ZoomInfo, etc)",
    }

    if o not in list(_map.keys()):
        return o
    else:
        for k, v in _map.items():
            if o == k:
                return v

