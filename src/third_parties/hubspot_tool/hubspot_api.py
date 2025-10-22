import logging
import requests
from django.conf import settings
from .settings import HUBSPOT_ACCESS_TOKEN
logger = logging.getLogger(__name__)

class HubspotAPI:
    headers = {
        "Authorization": f"Bearer {HUBSPOT_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    base_url = settings.HUBSPOT_API_URL

    def search_contact_by_email(self, email: str) -> list:
        if not email:
            raise ValueError("email cannot be None")
        endpoint = "/crm/v3/objects/contact/search"
        query = {
            "filterGroups": [
                {
                "filters": [
                    {
                    "propertyName": "email",
                    "operator": "EQ",
                    "value": email
                    }
                ]
                }
            ]
        }
        try:
            response = requests.post(f"{self.base_url}{endpoint}", headers=self.headers, json=query)
            if response.status_code == 200:
                results = response.json()
                return results.get("results", [])
            else:
                print(f"Error creating contact: {response.status_code}")
                return None
        except Exception as e:
            logger.error(str(e))
            return None

    def get_contact_id(self, email: str) -> str:
        contact_result = self.search_contact_by_email(email)
        contact_id = None
        if contact_result:
            contact_id = contact_result[0].get("id")
        return contact_id

    def create_or_update_contact(self, company_name: str, client_email: str,
            client_full_name: str,
            client_phone_number: str,
            job_title: str,
            message: str,
            ads_kwargs: dict,
            contact_kwargs: dict,
            cross_object: dict,
    ):
        if not company_name or not client_email:
            raise ValueError("company_name and client_email cannot be None")

        contacts = self.search_contact_by_email(client_email)
        endpoint = "/crm/v3/objects/contacts"

        # If search_contact_by_email returns None (error), treat as no contacts found
        if contacts is None:
            contacts = []

        # If no existing contact found -> create
        if len(contacts) == 0:
            first_name = None
            last_name = None
            if client_full_name:
                split_names = client_full_name.strip().split(' ', 1)
                first_name = split_names[0]
                if len(split_names) > 1:
                    last_name = split_names[1]

            # Create contact
            logger.info(f"Create new Hubspot contact: email: {client_email}, phone: {client_phone_number}," f"{ads_kwargs}, {cross_object}")
            contact = {
                "properties": {
                    "email": client_email,
                    "company": company_name,
                    "firstname": first_name,
                    "lastname": last_name,
                    "mobilephone": client_phone_number,
                    "phone": client_phone_number,
                    "jobtitle": job_title,
                    "message": message,
                    **contact_kwargs,
                    **ads_kwargs,
                    **cross_object,
                }
            }
            try:
                response = requests.post(f"{self.base_url}{endpoint}", json=contact, headers=self.headers)
                if response.status_code == 201:
                    contact = response.json()
                else:
                    logger.error(f"Could not create contact. {response.text}")
                    raise ValueError(response.text)
            except Exception as e:
                logger.exception(e)
                raise e
        else:
            # Update existing contact: pick the first match
            contact = contacts[0]
            contact_id = contact.get("id")
            if not contact_id:
                logger.error("Found contact without id. Aborting update.")
                raise ValueError("Found contact without id")

            properties = {
                "company": company_name,
                "jobtitle": job_title,
                "message": message,
                **contact_kwargs,
                **ads_kwargs,
                **cross_object,
            }

            # Names handling
            if client_full_name:
                split_names = client_full_name.strip().split(' ', 1)
                properties["firstname"] = split_names[0]
                if len(split_names) > 1:
                    properties["lastname"] = split_names[1]
            else:
                # don't overwrite firstname/lastname if not provided
                properties.pop("firstname", None)
                properties.pop("lastname", None)

            update_payload = {"properties": properties}
            patch_endpoint = f"{endpoint}/{contact_id}"
            try:
                response = requests.patch(f"{self.base_url}{patch_endpoint}", json=update_payload, headers=self.headers)
                if response.status_code in (200, 204):
                    # HubSpot returns 200 with the updated object; 204 is uncommon but treat as success
                    if response.status_code == 200:
                        contact = response.json()
                    else:
                        # If 204, re-fetch contact to return latest state
                        contact = self.search_contact_by_email(client_email)[0]
                else:
                    logger.error(f"Could not update contact {contact_id}. {response.status_code} {response.text}")
                    raise ValueError(response.text)
            except Exception as e:
                logger.exception(e)
                raise e
        return contact
