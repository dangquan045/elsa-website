from elsa_dw.zoho.crm import CRMClient
import logging

logging.basicConfig(format="%(asctime)s.%(msecs)03d (%(process)5d) %(levelname)-7s [%(name)s:%(lineno)d] %(message)s")
logger = logging.getLogger(__name__)
crm_client = CRMClient()
acc_list = ['392868594750892', '565805704186405']


def get_lead_by_lead_id(lead_id):
    return crm_client.leads.get_lead(record_id=lead_id)


def get_deal_from_deal_zoho(deal_id):
    return crm_client.deals.get_deal(record_id=deal_id, fields=['Owner', 'Sale_Level'])


if __name__ == '__main__':

    # start = time.time()
    # new = 3360854000096062337
    converted = 3360854000096084103
    non_exist = 4360854000096062337
    # deal_id = 3360854000096094174
    print(get_lead_by_lead_id(3360854000097883780))
    # _get_ad_info(23844365936110009)
