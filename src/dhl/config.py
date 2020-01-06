dhl_request = {
    "labelRequest": {
        "hdr": {
            "messageType": "LABEL",
            "accessToken": None,
            "messageDateTime": None,
            "messageVersion": "1.4",
            "messageLanguage": "en"
        },
        "bd": {
            "inlineLabelReturn": "Y",
            "pickupAccountId": "5350105",
            "soldToAccountId": "5261719069",
            "handoverMethod": 1,
            "shipmentItems": [
                {
                    "consigneeAddress": {
                    },
                    "shipmentID": None,  # "2TH15107346524631", #crm_id
                    "packageDesc": None,  # "PKG_desc",
                    "totalWeight": 1,
                    "totalWeightUOM": "G",
                    "dimensionUOM": "cm",
                    "height": 120.0,
                    "length": 5.0,
                    "width": 0.0,
                    "productCode": "PDE",
                    "codValue": None,  # client_info['amount']
                    "currency": "VND",

                    "valueAddedServices": {
                        "valueAddedService": [
                            {
                                "vasCode": "OBOX"
                            }
                        ]
                    },
                }
            ],
            "label": {
                "pageSize": "400x600",
                "format": "PNG",
                "layout": "1x1"
            }
        }
    }
}

tracking_request = {
    "trackItemRequest": {
        "hdr": {
            "messageType": "TRACKITEM",
            "accessToken": None,
            "messageDateTime": None,
            "messageVersion": "1.0",
            "messageLanguage": "en"
        },
        "bd": {
            "pickupAccountId": "5350105",
            "soldToAccountId": "5261719069",
            "ePODRequired": "Y",
            "trackingReferenceNumber": []
        }
    }
}

delivery_status = {
    "621": "Delivery was attempted: restricted access",
    "622": "Delivery was attempted: unable to deliver as instructed",
    "71005": "Submitted",
    "77015": "Processed at facility",
    "77066": "Arrival at destination facility",
    "77090": "Out for delivery",
    "77093": "Successfully delivered",
    "77098": "Delivery was refused",
    "77101": "Delivery was attempted: insufficient address",
    "77102": "Shipment redirected to new address",
    "77117": "Shipment on hold for return or disposal",
    "77222": "Cod amount has been remitted",
    "77123": "Shipment data received",
    "77169": "Departed from facility",
    "77170": "Delivery was attempted: closed premises",
    "77171": "Delivery was attempted: no one at home",
    "77172": "Shipment on hold for payment",
    "77173": "Delivery was attempted",
    "77174": "Return shipment was successfully delivered",
    "77177": "Arrived at facility",
    "77178": "Arrived at facility",
    "77180": "Departed from facility",
    "77184": "Processed at delivery facility",
    "77206": "Shipment picked up",
    "77207": "Delivery reschduled",
    "77208": "Enroute to facility",
    "77223": "Cod amount has been deposited",
    "77232": "Return shipment out for delivery",
    "77234": "Reject after opening",
    "77236": "Shipment has arrived at service point",
    "77239": "Return shipment being processed",
    "77240": "Paper pod begin processed",
    "77241": "Paper pod has been successfully delivered",
    "77243": "Item reported missing",
    "77250": "Return initiated",
    "77272": "Shipment cancelled by customer",
    "77273": "Shipment abandoned by customer",
    "77298": "Return shipment arrived at facility",
    "77300": "Return shipment has depart facility",
    "77305": "Shipment data edited",
    "77307": "Return sorted to delivery facility *",
    "77467": "Return processed at delivery facility *",
    "77429": "Shipment picked up failed"
}

delivery_status_sms_code = {
    '77090': 'out_for_delivery'
}
