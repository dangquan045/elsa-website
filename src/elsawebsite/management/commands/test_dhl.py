import logging

from django.core.management.base import BaseCommand, CommandError

from dhl.models import Shipment
from dhl import config
from elsawebsite.utils import zoho
from elsawebsite.utils.fpt import cal_fpt_sms_api
from elsawebsite.utils.zoho import get_data_from_deal


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    @staticmethod
    def query():
        """ No need to care about below status
            "77239": "Return shipment being processed"
            "77307": "Return sorted to delivery facility *",
            "77467": "Return processed at delivery facility *",
            "77300": "Return shipment has depart facility",
            "77298": "Return shipment arrived at facility",
            "77232": "Return shipment out for delivery"
            "77174": "Return shipment was successfully delivered"
            "77222": "Cod amount has been remitted
            "77272": "Shipment cancelled by customer" (đối với đơn đăng bị sai thông tin nên Shop cancel)
        """
        shipment_ids = []
        queryset = Shipment.objects.filter(remitted=False, partner=None).exclude(
            delivery_status__in=('77222', '77272', '77239', '77307', '77467', '77300', '77298', '77232', '77174')
        ).values_list('dhl_id', flat=True)

        for query in queryset:
            shipment_ids.append(query)
        return shipment_ids

    def is_status_changed(self, dhl_id, delivery_status, delivery_status_on_sms):
        try:
            t = Shipment.objects.get(dhl_id=dhl_id)
            order_id = t.fpt_sms_order_id
            print(f"{delivery_status} {t.delivery_status} {order_id} {delivery_status != t.delivery_status}")
            if order_id and delivery_status != t.delivery_status:
                logging.info(f'Cronjob dhl - update_delivery_status: crm_id {dhl_id.replace("VNBWA", "")} - sms_order_id {order_id}')
                t.delivery_status = delivery_status
                t.delivery_message = delivery_status_on_sms
                if delivery_status == '77222':
                    t.remitted = True
                t.save()
                return order_id
        except Shipment.DoesNotExist:
            self.stdout.write(f"ERROROROROROROROROROROROROR", ending='\n')
            logging.warning(f'Cronjob dhl - update_sms_delivery_status: dhl_id {dhl_id} not in Shipment table')
        return 0

    def handle(self, *args, **options):
        # from dhl.utils import get_tracking_status
        deal_id = '3360854000058057052'
        dhl_id = 'VNBWA3360854000058057052'
        #
        # self.stdout.write(f"Result {get_tracking_status([f'{dhl_id}'])}", ending='\n')
        # shipment_ids = self.query()
        # chunks = [shipment_ids[x:x + 100] for x in range(0, len(shipment_ids), 99)]
        # for chunk in chunks:
        #     if dhl_id in chunk:
        #         self.stdout.write(f"Result {chunk}", ending='\n')
        #         shipment_status = {'VNBWA3360854000033331900': '77223', 'VNBWA3360854000033214438': '77223', 'VNBWA3360854000034416077': '77223', 'VNBWA3360854000034523537': '77223', 'VNBWA3360854000034570141': '77223', 'VNBWA3360854000034567350': '77223', 'VNBWA3360854000034794396': '77223', 'VNBWA3360854000034771256': '77223', 'VNBWA3360854000034811524': '77223', 'VNBWA3360854000035262657': '77223', 'VNBWA3360854000035211334': '77223', 'VNBWA3360854000035453342': '77223', 'VNBWA3360854000035981841': '77223', 'VNBWA3360854000036237822': '77223', 'VNBWA3360854000036769836': '77223', 'VNBWA3360854000038763527': '77223', 'VNBWA3360854000039075292': '77223', 'VNBWA3360854000039096784': '77223', 'VNBWA3360854000039324128': '77223', 'VNBWA3360854000039088154': '77223', 'VNBWA3360854000044930457': '77223', 'VNBWA3360854000045129176': '77223', 'VNBWA3360854000044226869': '77223', 'VNBWA3360854000044871423': '77223', 'VNBWA3360854000048900280': '77223', 'VNBWA3360854000049432030': '77223', 'VNBWA3360854000049432226': '77223', 'VNBWA3360854000049705119': '77223', 'VNBWA3360854000049440361': '77223', 'VNBWA3360854000049848110': '77223', 'VNBWA3360854000049839552': '77223', 'VNBWA3360854000049904057': '77223', 'VNBWA3360854000049939090': '77223', 'VNBWA3360854000049944422': '77223', 'VNBWA3360854000049934509': '77223', 'VNBWA3360854000050117586': '77223', 'VNBWA3360854000050117782': '77223', 'VNBWA3360854000050103313': '77223', 'VNBWA3360854000050169133': '77223', 'VNBWA3360854000050287394': '77223', 'VNBWA3360854000050242574': '77223', 'VNBWA3360854000050291107': '77223', 'VNBWA3360854000050287874': '77223', 'VNBWA3360854000050285786': '77223', 'VNBWA3360854000050238759': '77223', 'VNBWA3360854000050278619': '77223', 'VNBWA3360854000050241716': '77223', 'VNBWA3360854000050238858': '77223', 'VNBWA3360854000050295907': '77223', 'VNBWA3360854000050328090': '77223', 'VNBWA3360854000050333009': '77223', 'VNBWA3360854000050321169': '77223', 'VNBWA3360854000050443819': '77223', 'VNBWA3360854000055184212': '77098', 'VNBWA3360854000057006987': '77171', 'VNBWA3360854000057119526': '77222', 'VNBWA3360854000058057052': '77093', 'VNBWA3360854000058044093': '77093', 'VNBWA3360854000058032163': '77093', 'VNBWA3360854000058014149': '77093', 'VNBWA3360854000058057357': '77171', 'VNBWA3360854000058034372': '77093', 'VNBWA3360854000054521549': '77169', 'VNBWA3360854000058104028': '77169'}
        #         # self.stdout.write(f"Result {shipment_status}", ending='\n')
        #         for _id in shipment_status:
        #             # print(_id, dhl_id, _id == dhl_id)
        #             if _id == dhl_id:
        #                 status_name = config.delivery_status.get(shipment_status[_id])
        #                 delivery_status_on_sms = config.delivery_status_sms_code.get(shipment_status[_id], status_name)
        #                 order_id = self.is_status_changed(_id, shipment_status[_id], delivery_status_on_sms)
        #                 self.stdout.write(f"Result {order_id}", ending='\n')
        # x = zoho.get_deal_from_deal_zoho('3360854000058057052')
        # print(x)
        # print(zoho.get_info_from_contact_zoho(x['Contact_Name']['id']))
        fpt_api_url = 'api/v1/orders/create-order'
        name, email, phone, membership, crm_id, stage = get_data_from_deal('3360854000058057052')
        body = {"phone": phone, "payment_method": 'COD', "email": email, "name": name, "payment_status": 0,
                "delivery_status_code": 0, "product_code": membership, "deal_id": deal_id, "stage": stage}
        response = cal_fpt_sms_api(fpt_api_url, body)
        print(f'{response.text} {response.headers}')
        print(response.json()['data']['id'])
