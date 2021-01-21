import json
import requests
import logging

from django.conf import settings

from dhl.models import Shipment
from elsawebsite.utils.cod import create_new_shipment

logger = logging.getLogger(__name__)

ghtk_delivery_status = {
    '-1': "Hủy đơn hàng",
    '1': "Chưa tiếp nhận",
    '2': "Đã tiếp nhận",
    '3': "Đã lấy hàng/Đã nhập kho",
    '4': "Đã điều phối giao hàng/Đang giao hàng",
    '5': "Đã giao hàng/Chưa đối soát",
    '6': "Đã đối soát",
    '7': "Không lấy được hàng",
    '8': "Hoãn lấy hàng",
    '9': "Không giao được hàng",
    '10': "Delay giao hàng",
    '11': "Đã đối soát công nợ trả hàng",
    '12': "Đã điều phối lấy hàng/Đang lấy hàng",
    '13': "Đơn hàng bồi hoàn",
    '20': "Đang trả hàng (COD cầm hàng đi trả)",
    '21': "Đã trả hàng (COD đã trả xong hàng)",
    '123': "Shipper báo đã lấy hàng",
    '127': "Shipper (nhân viên lấy/giao hàng) báo không lấy được hàng",
    '128': "Shipper báo delay lấy hàng",
    '45': "Shipper báo đã giao hàng",
    '49': "Shipper báo không giao được giao hàng",
    '410': "Shipper báo delay giao hàng"
}

ghtk_delivery_status_sms_code = {
    '4': 'delivering'
}


def giaohang_driver(client_info, crm_id):
    shipment_status, status, error = post_to_giaohang(client_info, crm_id)
    logger.info(f'giaohang_driver: crm_id {crm_id} with info {client_info}')
    if shipment_status:
        # new_shipment = Shipment(dhl_id="VNBWA" + crm_id,
        #                         delivery_status="1",
        #                         delivery_message=ghtk_delivery_status.get("1"),
        #                         partner='ghtk')
        # new_shipment.save()
        create_new_shipment(crm_id, 
                            delivery_status="1",
                            delivery_message=ghtk_delivery_status.get("1"),
                            partner='ghtk')
    return shipment_status, status, error


def post_to_giaohang(client_info, crm_id):
    # post new order to giaohang
    try:
        url = "https://services.giaohangtietkiem.vn"
        endpoint = "/services/shipment/order/?ver=1.5"

        headers = {"Token": settings.GHTK_TOKEN,
                   "Content-Type": "application/json"}
        data = {
            "products": [{"name": client_info["membership"], "quantity": 1, "weight": .01,
                          "product_code": client_info["package"]}],
            "order": {
                "id": crm_id,
                "pick_name": client_info["pick_name"],
                "pick_address": client_info["pick_address"],
                "pick_province": "TP. Ho Chi Minh",
                "pick_district": "Quan Binh Thanh",
                "pick_ward": "Phuong 14",
                "pick_tel": client_info["pick_tel"],
                "name": client_info["client_name"],
                "province": client_info["client_city"],
                "district": client_info["client_district"],
                "ward": client_info["client_ward"],
                "hamlet": "KHÁC",
                "address": client_info["address"],
                "tel": client_info["tel"],
                "is_freeship": "1",
                "pick_money": client_info["amount"],
                "note": client_info["note"],
                "value": client_info["amount"],
            }
        }
        giaohang_response = requests.post(url + endpoint, json=data, headers=headers)
        logger.info(f'post_to_giaohang: crm_id {crm_id} with info {json.loads(giaohang_response.text)}')
        shipment_status = json.loads(giaohang_response.text)['success']
        status = "Success"
        if not shipment_status:
            try:
                error = json.loads(giaohang_response.text)['error']['code']
            except:
                error = json.loads(giaohang_response.text)['message']
            status = "Fail"
            return shipment_status, status, error
        return shipment_status, status, ""
    except Exception as e:
        logger.exception("Post to giaohang failed")
    return False, "Fail", ""
