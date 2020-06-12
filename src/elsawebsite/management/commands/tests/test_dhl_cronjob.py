import logging
import time

from django.core.management.base import BaseCommand, CommandError

from dhl.models import Shipment
from dhl import config
from elsawebsite.utils import zoho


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

    @staticmethod
    def is_status_changed_new(dhl_id, delivery_status, delivery_status_on_sms):
        return Shipment.objects.filter(dhl_id=dhl_id) \
            .exclude(delivery_status=delivery_status) \
            .update(delivery_status=delivery_status,
                    delivery_message=delivery_status_on_sms,
                    remitted=delivery_status == '77222')

    def is_status_changed(self, dhl_id, delivery_status, delivery_status_on_sms):
        try:
            t = Shipment.objects.get(dhl_id=dhl_id)
            order_id = t.fpt_sms_order_id
            # print(f"{delivery_status} {t.delivery_status} {order_id} {delivery_status != t.delivery_status}")
            if order_id and delivery_status != t.delivery_status:
                # logging.info(f'Cronjob dhl - update_delivery_status: crm_id {dhl_id.replace("VNBWA", "")} - sms_order_id {order_id}')
                t.delivery_status = delivery_status
                t.delivery_message = delivery_status_on_sms
                if delivery_status == '77222':
                    t.remitted = True
                t.save()
                return order_id
        except Shipment.DoesNotExist:
            self.stdout.write(f"ERROR", ending='\n')
            # logging.warning(f'Cronjob dhl - update_sms_delivery_status: dhl_id {dhl_id} not in Shipment table')
        return 0

    def test(self):
        from dhl.utils import get_tracking_status
        deal_id = '3360854000075359031'
        dhl_id = f'VNBWA{deal_id}'

        shipment_ids = self.query()
        chunks = [shipment_ids[x:x + 100] for x in range(0, len(shipment_ids), 99)]
        for chunk in chunks:
            if dhl_id in chunk:
                self.stdout.write(f"Result {chunk}", ending='\n')
                shipment_status = get_tracking_status([f'{dhl_id}'])
                # self.stdout.write(f"Result {shipment_status}", ending='\n')
                for _id in shipment_status:
                    print(_id, dhl_id, _id == dhl_id)
                    if _id == dhl_id:
                        status_name = config.delivery_status.get(shipment_status[_id])
                        delivery_status_on_sms = config.delivery_status_sms_code.get(shipment_status[_id], status_name)
                        order_id = self.is_status_changed(_id, shipment_status[_id], delivery_status_on_sms)
                        self.stdout.write(f"Result {order_id}", ending='\n')
        x = zoho.get_deal_from_deal_zoho(deal_id)
        # print(x)
        print(zoho.get_info_from_contact_zoho(x['Contact_Name']['id']))

    def test_new_method(self):
        deal_id = '3360854000075359031'
        dhl_id = f'VNBWA{deal_id}'
        x = time.time()
        for i in range(100):
            order_id = self.is_status_changed(dhl_id, str(i), 'test')
            # print(f"Result {order_id}")
        print(time.time() - x)

        x = time.time()
        for i in range(100):
            order_id = self.is_status_changed_new(dhl_id, str(i), 'test2')
            # print(f"Result {order_id}")
        print(time.time() - x)

    def handle(self, *args, **options):
        self.test_new_method()
