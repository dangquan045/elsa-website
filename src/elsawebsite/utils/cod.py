from dhl.models import Shipment
from elsawebsite.utils.fpt import send_to_fpt_cod
from elsawebsite.utils.zoho import get_data_from_deal


def create_new_shipment(crm_id, delivery_status='', delivery_message='', partner=''):
    record = dict(dhl_id="VNBWA" + crm_id,
                  delivery_status=delivery_status,
                  delivery_message=delivery_message, )
    if partner:
        record['partner'] = partner

    new_shipment = Shipment(**record)
    new_shipment.save()
    data = get_data_from_deal(crm_id)
    if data:
        send_to_fpt_cod(*data, shipment_object=new_shipment)

