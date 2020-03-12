import logging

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
            self.stdout.write(f"ERROR", ending='\n')
            logging.warning(f'Cronjob dhl - update_sms_delivery_status: dhl_id {dhl_id} not in Shipment table')
        return 0

    def remove(self, order_id):
        Shipment.objects.filter(dhl_id=order_id).delete()

    def handle(self, *args, **options):
        from dhl.utils import get_tracking_status

        shipment_ids = self.query()
        for order_id in shipment_ids:
            shipment_status = get_tracking_status([order_id])
            self.stdout.write(f"Result {shipment_status}", ending='\n')
            if not shipment_status:
                deal_info = zoho.get_deal_from_deal_zoho(order_id.replace("VNBWA", ""))
                if not deal_info:
                    print('can removed')
                    self.remove(order_id)
                if deal_info and deal_info.get('Stage') in ['Closed Won', 'Closed Lost', 'Duplicated']:
                    print('can removed')
                    self.remove(order_id)
                elif deal_info and deal_info.get('Stage') in ['Failed Delivery'] and deal_info.get('Last_Activity_Time', '2020-03') < '2020-03':
                    print('can removed')
                    self.remove(order_id)
                else:
                    print(f'need to check {order_id}')
                    print(deal_info)
