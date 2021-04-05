import json
import logging

import pendulum

from elsawebsite import settings
from elsawebsite.elsa_dw.zoho.auth.token_handler import TokenHandler
from elsawebsite.elsa_dw.zoho.crm.v2.client import CRMClient
from elsawebsite.utils.zoho import update_crm_fields
from helper import profile as pf
from .zoho_helpers import create_gspread_client

logger = logging.getLogger(__name__)
SUPER_ADMIN_EMAIL = 'crm.admin@elsanow.io'
SUPER_ADMIN_ID = '3360854000000161021'
UQ = ['C_3.3', 'E_1.3', 'E_2.3']
QL = ['E_1.1', 'E_1.2', 'E_2.1', 'E_2.2']
DEAL_QL = ['E_3.2', 'E_4.2', 'E_5.2']
WHITE_LIST_EMAIL = ['abc@gmail.com', 'crm.admin@elsanow.io', 'noinfo@elsanow.io', 'noinfor@elsanow.io',
                    'pm@elsanow.io']
TODAY = pendulum.today(tz='Asia/Ho_Chi_Minh')

"""
['current_lead', '#1_duped_lead', '#2_duped_lead', '#n_duped_lead']

- 0: Current lead
- 1: Exists lead
"""


def token_handler(refresh=False):
    if not refresh:
        return TokenHandler().token_controller()
    else:
        return TokenHandler().refresh_access_token()


def crm_client_handler(refresh=False):
    crm_token = token_handler(refresh=refresh)
    crm_client = CRMClient(crm_token=crm_token)
    return crm_client


def convert_phone_number(phone_number: str):
    """
    VIETTEL: 086, 096, 097, 098 | 016 ==> 03 | 032, 033, 034, 035, 036, 037, 038, 039
    VINAPHONE: 088, 091, 094 | 0123 > 083, 0124 > 084, 0125 > 085, 0127 > 081, 0129 > 082
    MOBIPHONE: 089, 090, 093 | 0120 > 070, 0121 > 079, 0122 > 077, 0126 > 076, 0128 > 078
    VIETNAMMOBILE: 092, 056, 058
    GMOBILE: 099, 059
    """
    if len(phone_number) <= 10:
        return phone_number
    else:
        if phone_number.startswith('84'):
            if phone_number[2:3] == '0':
                phone_number = phone_number[2:]
            else:
                phone_number = '0' + phone_number[2:]
        elif phone_number.startswith('+84'):
            if phone_number[3:4] == '0':
                phone_number = phone_number[3:]
            else:
                phone_number = '0' + phone_number[3:]

    return phone_number


def junk_lead_handler(lead_id, phone_number):
    phone_number = convert_phone_number(phone_number)
    if len(phone_number) != 10:
        logger.info(f"junk_lead_handler:: {lead_id} <== set CRM Reason: C3_Junk.")
        update_crm_reason_v2(lead_id, 'C3_Junk')
        return True
    else:
        return False


def update_crm_reason_v2(lead_id, reason):
    return update_crm_fields(record_id=lead_id,
                             field_value={
                                 'CRM_Reason_V2': reason
                             },
                             _type='LEAD')


def send_email_to_owner(current_lead_id, current_lead_name, current_created_time, email_owner, phone_number):
    subject_email, from_email = f'[CRM - DUPLICATED LEAD] - {current_lead_id} ', settings.EMAIL_HOST_USER
    content_email = f'Lead {current_lead_id} - {current_lead_name} được tạo vào lúc {current_created_time} .' \
                    'Có số điện thoại đăng ký trùng với Leads/Deals của bạn trong vòng 30 ngày qua.' \
                    f'Vui lòng xem thêm thông tin tại đây: https://search.zoho.com/search?q={phone_number}&s=crm .' \
                    'CRM Manager - Tomia'

    to_emails = [email_owner, 'crm.admin@elsanow.io']
    try:
        pf.send_email_async(subject_email, content_email, from_email, to_emails)
    except Exception as e:
        raise e


def insert_duplicated_record_to_spreadsheet(current_lead_id, email, lead_name, phone, created_time, lead_owner):
    lead_link = f'https://crm.zoho.com/crm/org670830725/tab/Leads/{current_lead_id}'
    client = create_gspread_client().open_by_key('1ceRxwgvXpNln_SyWuJvlvTFd811ECgdquH_cT7TU2cY')
    update_time = pendulum.now(tz='Asia/Ho_Chi_Minh').to_date_string()
    ws = client.worksheet('api_duplicated_list')
    row = [update_time, email, lead_name, phone, created_time, lead_owner, lead_link]
    ws.append_row(values=row)


def search_lead_by_phone(current_lead_id, current_lead_name, current_created_time, phone, email) -> bool:
    crm_client = crm_client_handler()
    try:
        P_response = crm_client.LEADS.search_lead(phone=phone)
        P_response_json: dict = {}
        if junk_lead_handler(lead_id=current_lead_id, phone_number=phone):
            return False

        elif P_response.status_code == 204:
            # Can not find the record
            attempts_retry = 3  # Increase attempts = 3, total 9s
            import time
            while attempts_retry > 0:
                time.sleep(3)
                _P_response = crm_client.LEADS.search_lead(phone=phone)
                if _P_response.status_code == 204:
                    attempts_retry += -1
                elif _P_response.status_code == 200:
                    P_response_json = json.loads(_P_response.text)
                    break
                else:
                    logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 204 after tried 3 times. "
                                f"There is no content available for the request.")
                    return True

        elif P_response.status_code == 200:
            P_response_json = json.loads(P_response.text)

        elif P_response.status_code == 401:
            logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 401. Hence refreshing...")
            crm_client = crm_client_handler(refresh=True)
            P_response = crm_client.LEADS.search_lead(phone=phone)
            P_response_json = json.loads(P_response.text)

        P_info = P_response_json.get('info', None)

        if not P_info:
            P_count = 0
        else:
            P_count = P_info.get('count', 0)

        if P_count <= 1:
            # Case No.1: Unique lead
            logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 200. Case: Unique lead")
            return False
        else:
            # Case No.2: Duplicated lead
            P_data = P_response_json['data']
            Sub_Level_V2 = P_data[1]['Sub_Level_V2']
            if P_data[0]['$converted']:
                logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} was converted.")
                return True

            elif Sub_Level_V2 in UQ:
                # Case unqualified lead
                logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 200. Case: Unqualified lead")
                return True

            else:
                list_owner_email: list = []
                owner_ids: list = []
                owner_name: list = []
                for i in P_data:
                    # Get owner infos from P
                    list_owner_email.append(i['Owner']['email'])
                    owner_ids.append(i['Owner']['id'])
                    owner_name.append(i['Owner']['name'])

                if str(owner_ids[0]) != SUPER_ADMIN_ID:
                    # Case a lead was assigned to saleman.
                    logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 200. A lead was assigned to saleman. ")
                    return True

                # Case qualified lead/converted but found more than 2 leads/deals
                P_created_time = pendulum.parse(P_data[1]['Created_Time'], tz='Asia/Ho_Chi_Minh')

                if TODAY.diff(P_created_time).in_days() > 30:
                    # In case > T30
                    logger.info(
                        f"search_lead_by_phone:: Handle lead {current_lead_id} GET 200. Case greater than 30 days")
                    return False
                else:
                    try:
                        if str(crm_client.USERS.get_user_status(owner_ids[0])).lower() == 'active':
                            # Return lead to the last owner
                            update_crm_fields(record_id=current_lead_id,
                                              field_value={
                                                  'Owner': {
                                                      'id': owner_ids[1],
                                                  },
                                                  'CRM_Reason_V2': 'C3_Duplicated',
                                              },
                                              _type='LEAD')

                            send_email_to_owner(current_lead_id, current_lead_name, current_created_time,
                                                list_owner_email[1], phone)

                            insert_duplicated_record_to_spreadsheet(current_lead_id=current_lead_id, email=email,
                                                                    lead_name=current_lead_name, phone=phone,
                                                                    created_time=current_created_time,
                                                                    lead_owner=owner_name[1])
                            logger.info(
                                f"search_lead_by_phone:: Handle lead {current_lead_id} GET 200. Updated CRM Reason")
                            return True
                        else:
                            logger.info(
                                f"search_lead_by_phone:: Handle lead {current_lead_id} >> {owner_ids[0]} was deactivated.")
                            return False
                    except Exception as e:
                        logger.error(
                            f"search_lead_by_phone:: Handle lead {current_lead_id} << Get an error when check User status, cause {e}.")
                        return False

    except Exception as ex:
        raise ex


def search_lead_by_email(current_lead_id, current_lead_name, current_created_time, phone: str, email: str) -> bool:

    if email.__contains__('test') or email.__contains__('dev') or email.__contains__('elsanow.io') or email in WHITE_LIST_EMAIL:
        return True

    else:
        try:
            crm_client = crm_client_handler()
            E_response = crm_client.LEADS.search_lead(email=email)
            E_response_json: dict = {}

            if E_response.status_code == 204:
                # Can not find the record
                attempts_retry = 2
                import time
                while attempts_retry > 0:
                    time.sleep(3)
                    _E_response = crm_client.LEADS.search_lead(email=email)
                    if _E_response.status_code == 204:
                        attempts_retry += -1
                    elif _E_response.status_code == 200:
                        E_response_json = json.loads(_E_response.text)
                        break
                    else:
                        logger.info(f"search_lead_by_phone:: Handle lead {current_lead_id} GET 204 after tried 3 times. "
                                    f"There is no content available for the request.")
                        return True

            elif E_response.status_code == 200:
                E_response_json = json.loads(E_response.text)

            elif E_response.status_code == 401:
                logger.info(f"search_lead_by_email:: Handle lead {current_lead_id} GET 401. Hence refreshing...")
                crm_client = crm_client_handler(refresh=True)
                E_response = crm_client.LEADS.search_lead(email=email)
                E_response_json = json.loads(E_response.text)

            E_info = E_response_json.get('info', None)

            if not E_info:
                E_count = 0
            else:
                E_count = E_info.get('count', 0)

            if E_count <= 1:
                # Case No.1: Unique lead
                logger.info(f"search_lead_by_email:: Handle lead {current_lead_id} GET 200. Case: Unique lead")
                return False
            else:
                # Case No.2: Duplicated lead
                P_data = E_response_json['data']
                Sub_Level_V2 = P_data[1]['Sub_Level_V2']
                if Sub_Level_V2 in UQ:
                    # Case unqualified lead
                    logger.info(f"search_lead_by_email:: Handle lead {current_lead_id} GET 200. Case: Unqualified lead")
                    return True
                else:
                    list_owner_email: list = []
                    owner_ids: list = []
                    owner_name: list = []
                    for i in P_data:
                        # Get owner infos from P
                        list_owner_email.append(i['Owner']['email'])
                        owner_ids.append(i['Owner']['id'])
                        owner_name.append(i['Owner']['name'])

                    # Case qualified lead/converted but found more than 2 leads/deals
                    P_created_time = pendulum.parse(P_data[1]['Created_Time'], tz='Asia/Ho_Chi_Minh')

                    if TODAY.diff(P_created_time).in_days() > 30:
                        # In case > T30
                        logger.info(
                            f"search_lead_by_email:: Handle lead {current_lead_id} GET 200. Case greater than 30 days")
                        return False
                    else:
                        try:
                            if str(crm_client.USERS.get_user_status(owner_ids[0])).lower() == 'active':
                                # Return lead to the last owner
                                update_crm_fields(record_id=current_lead_id,
                                                  field_value={
                                                      'Owner': {
                                                          'id': owner_ids[1],
                                                      },
                                                      'CRM_Reason_V2': 'C3_Duplicated',
                                                  },
                                                  _type='LEAD')

                                send_email_to_owner(current_lead_id, current_lead_name, current_created_time,
                                                    list_owner_email[1], phone)

                                insert_duplicated_record_to_spreadsheet(current_lead_id=current_lead_id, email=email,
                                                                        lead_name=current_lead_name, phone=phone,
                                                                        created_time=current_created_time,
                                                                        lead_owner=owner_name[1])

                                logger.info(
                                    f"search_lead_by_email:: Handle lead {current_lead_id} GET 200. Updated CRM Reason")
                                return True
                            else:
                                logger.info(
                                    f"search_lead_by_email:: Handle lead {current_lead_id} >> {owner_ids[0]} was deactivated.")
                                return False
                        except Exception as e:
                            logger.error(
                                f"search_lead_by_email:: Handle lead {current_lead_id} << Get an error when check User status, cause {e}.")
                            return False

        except Exception as ex:
            raise ex

