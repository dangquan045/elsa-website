from dhl.models import Shipment
from dhl import config
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View
from elsawebsite.utils import zoho, fpt
from dhl.utils import *
import time
import logging
import json

logger = logging.getLogger(__name__)


class TestDHL(View):
    client_info = {}
    client_info["membership"] = "lifetime_membership"
    client_info["client_name"] = "Vien Van"
    client_info["client_city"] = "Hồ Chí Minh"
    client_info["client_district"] = "Quận Bình Thạnh"
    client_info["client_ward"] = "Phuong 2"
    client_info["tel"] = "1231231231"
    client_info["amount"] = 10000.00
    client_info["address"] = "92 Nguyễn Hữu Cảnh"

    def get(self, request):
        print(get_token())
        dhl_fields = fill_dhl_request(config.dhl_request, self.client_info, "12345678")
        print(dhl_fields)
        post_to_dhl(dhl_fields)
        return render(request, 'pages/about.html')


# class Tracking(View):
#     def update(self, *args):
#         self.update_sms_delivery_status(*args)
#         return self.update_zoho(*args)
#
#     @staticmethod
#     def update_sms_delivery_status(shipment_status):
#         _count = 0
#         for _id in shipment_status:
#             crm_id = _id.replace("VNBWA", "")
#             status = config.delivery_status.get(shipment_status[_id])
#             _count += fpt.update_sms_delivery_status(crm_id, shipment_status[_id],
#                                                      config.delivery_status_sms_code.get(shipment_status[_id], status))
#             if _count > 5:  # throttling here to prevent crashing sms server
#                 time.sleep(1)
#                 _count = 0
#
#     @staticmethod
#     def update_zoho(shipment_status):
#         zoho_access_token = zoho.get_zoho_token()
#         for _id in shipment_status:
#             crm_id = _id.replace("VNBWA", "")
#             response = zoho.update_shipment_status(crm_id, config.delivery_status.get(shipment_status[_id]),
#                                                    zoho_access_token=zoho_access_token)
#             logger.debug("Cronjob dhl - update zoho response: %s" % response)
#             if response and shipment_status[_id] == '77222':
#                 try:
#                     t = Shipment.objects.get(dhl_id=_id)
#                     t.remitted = True
#                     t.save()
#                 except Exception as e:
#                     logger.exception('Cronjob dhl - update shipment object')
#
#     @staticmethod
#     def get_tracking_status(chunk):
#         return get_tracking_status(chunk)
#
#     def get(self, request):
#         shipment_ids = []
#         queryset = Shipment.objects.filter(
#             remitted=False, partner=None).values_list('dhl_id', flat=True)
#
#         for query in queryset:
#             shipment_ids.append(query)
#
#         chunks = [shipment_ids[x:x+100] for x in range(0, len(shipment_ids), 99)]
#
#         for chunk in chunks:
#             shipment_status = self.get_tracking_status(chunk)
#             self.update(shipment_status)
#
#         return HttpResponse(json.dumps({'status': 200}),
#                             content_type='application/json',
#                             status=200
#                             )
#
#
# class SMSTracking(Tracking):
#     def update(self, *args):
#         return self.update_sms_delivery_status(*args)


class NewTracking(View):
    changed_status_count = 0

    def update(self, shipment_status):
        _count = 0
        for _id in shipment_status:
            status_name = config.delivery_status.get(shipment_status[_id])
            delivery_status_on_sms = config.delivery_status_sms_code.get(shipment_status[_id], status_name)
            if self.is_status_changed(_id, shipment_status[_id], delivery_status_on_sms):
                self.changed_status_count += 1
                self.update_zoho(_id, status_name)
                if self.is_sms_needed(_id, shipment_status[_id], delivery_status_on_sms):
                    _count += self.update_sms_delivery_status(_id, shipment_status[_id], delivery_status_on_sms)
                    if _count > 5:  # throttling here to prevent crashing sms server
                        time.sleep(1)
                        _count = 0
        logger.info(f'Cronjob dhl - processed {self.changed_status_count} dhl changed status order')

    @staticmethod
    def is_sms_needed(dhl_id, delivery_status, delivery_status_on_sms):
        if delivery_status_on_sms not in ('out_for_delivery', 'delivering'):
            return 0
        return 1

    @staticmethod
    def is_status_changed(dhl_id, delivery_status, delivery_status_on_sms):
        return Shipment.objects.filter(dhl_id=dhl_id) \
            .exclude(delivery_status=delivery_status) \
            .update(delivery_status=delivery_status,
                    delivery_message=delivery_status_on_sms,
                    remitted=delivery_status == '77222')
        # try:
        #     t = Shipment.objects.get(dhl_id=dhl_id)
        #     order_id = t.fpt_sms_order_id
        #     if order_id and delivery_status != t.delivery_status:
        #         logger.info(f'Cronjob dhl - update_delivery_status: crm_id {dhl_id.replace("VNBWA", "")} - sms_order_id {order_id}')
        #         t.delivery_status = delivery_status
        #         t.delivery_message = delivery_status_on_sms
        #         if delivery_status == '77222':
        #             t.remitted = True
        #         t.save()
        #         return order_id
        # except Shipment.DoesNotExist:
        #     logger.warning(f'Cronjob dhl - update_sms_delivery_status: dhl_id {dhl_id} not in Shipment table')
        # return 0

    @staticmethod
    def update_sms_delivery_status(order_id, delivery_status, delivery_status_on_sms):
        return fpt.update_sms_delivery_status_api(order_id, delivery_status, delivery_status_on_sms)

    @staticmethod
    def update_zoho(_id, status_name):
        crm_id = _id.replace("VNBWA", "")
        zoho.update_shipment_status(record_id=crm_id, delivery_status=status_name, delivery_partners='DHL')

    @staticmethod
    def get_tracking_status(chunk):
        return get_tracking_status(chunk)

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

    def get(self, request):
        shipment_ids = self.query()
        logger.info(f'Cronjob dhl - number of query rows {len(shipment_ids)}')
        chunks = [shipment_ids[x:x + 100] for x in range(0, len(shipment_ids), 99)]

        # zoho.get_zoho_token(refresh=True)  # refresh token to avoid token expired
        # zoho.get_zoho_token()  # token is set to fake-expired sooner than normal 15 minutes so enough time to process

        self.changed_status_count = 0
        for chunk in chunks:
            shipment_status = self.get_tracking_status(chunk)
            self.update(shipment_status)

        return HttpResponse(json.dumps({'status': 200}),
                            content_type='application/json',
                            status=200
                            )
