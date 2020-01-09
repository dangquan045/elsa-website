from dhl.models import Shipment
from dhl.config import dhl_request, delivery_status, delivery_status_sms_code
from django.http import HttpResponse
from django.shortcuts import render
from django.views import View
from elsawebsite.utils import zoho, fpt
from dhl.utils import *
import time
import logging
import json

logger = logging.getLogger('logdna')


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
        dhl_fields = fill_dhl_request(dhl_request, self.client_info, "12345678")
        print(dhl_fields)
        post_to_dhl(dhl_fields)
        return render(request, 'pages/about.html')


class Tracking(View):
    def update(self, *args):
        self.update_sms_delivery_status(*args)
        return self.update_zoho(*args)

    @staticmethod
    def update_sms_delivery_status(shipment_status):
        _count = 0
        for _id in shipment_status:
            crm_id = _id.replace("VNBWA", "")
            status = delivery_status.get(shipment_status[_id])
            _count += fpt.update_sms_delivery_status(crm_id, shipment_status[_id],
                                                     delivery_status_sms_code.get(shipment_status[_id], status))
            if _count > 5:  # throttling here to prevent crashing sms server
                time.sleep(1)
                _count = 0

    @staticmethod
    def update_zoho(shipment_status):
        zoho_access_token = zoho.get_zoho_token()
        for _id in shipment_status:
            crm_id = _id.replace("VNBWA", "")
            response = zoho.update_shipment_status(crm_id, delivery_status.get(shipment_status[_id]),
                                                   zoho_access_token=zoho_access_token)
            logger.debug("update zoho response: %s" % response)
            if response and shipment_status[_id] == '77222':
                try:
                    t = Shipment.objects.get(dhl_id=_id)
                    t.remitted = True
                    t.save()
                except Exception as e:
                    logger.exception('update shipment object')

    @staticmethod
    def get_tracking_status(chunk):
        return get_tracking_status(chunk)

    def get(self, request):
        shipment_ids = []
        queryset = Shipment.objects.filter(
            remitted=False, partner=None).values_list('dhl_id', flat=True)

        for query in queryset:
            shipment_ids.append(query)

        chunks = [shipment_ids[x:x+100] for x in range(0, len(shipment_ids), 99)]

        for chunk in chunks:
            shipment_status = self.get_tracking_status(chunk)
            # TODO: only update order with status changed
            self.update(shipment_status)

        return HttpResponse(json.dumps({'status': 200}),
                            content_type='application/json',
                            status=200
                            )


class SMSTracking(Tracking):
    def update(self, *args):
        return self.update_sms_delivery_status(*args)
