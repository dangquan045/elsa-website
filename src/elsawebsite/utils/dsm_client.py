import requests
import json
import logging
from os import environ
from helper import profile as pf

DSM_API_KEY = environ.get('DSM_API_KEY')
logger = logging.getLogger("dsm_client")


@pf.run_async_in_thread
@pf.exception_catch
def send_data_to_dsm_server(crm_id: str, lead_source: str, method: str,
                            user_info: dict, discount_info: dict):
    url = "http://direct-sales.elsanow.co/api/successpayment_sync"
    headers = {"X-AUTH-I-ELSA-WEBSITE": DSM_API_KEY}
    data = {
        "crm_id": crm_id,
        "lead_source": lead_source,
        "method": method,
        "user_info": user_info,
        "discount_info": discount_info
    }
    response = requests.post(url, headers=headers, data=json.dumps(data))
    if response.status_code != 200:
        logger.error(f"Send data to dsm server get error, status code {response.status_code}, "
                     f"cause {response.text}")
