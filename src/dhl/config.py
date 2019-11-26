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
					"shipmentID": None,    # "2TH15107346524631", #crm_id
					"packageDesc": None,   # "PKG_desc",
					"totalWeight": 1,
					"totalWeightUOM": "G",
					"dimensionUOM": "cm",
					"height": 120.0,
					"length": 5.0,
					"width": 0.0,
					"productCode": "PDE",
					"codValue": None,      # client_info['amount']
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
	"621": "DELIVERY WAS ATTEMPTED: RESTRICTED ACCESS",
	"622": "DELIVERY WAS ATTEMPTED: UNABLE TO DELIVER AS INSTRUCTED",
	"71005": "SUBMITTED",
	"77015": "PROCESSED AT FACILITY",
	"77066": "ARRIVAL AT DESTINATION FACILITY",
	"77090": "OUT FOR DELIVERY",
	"77093": "SUCCESSFULLY DELIVERED",
	"77098": "DELIVERY WAS REFUSED",
	"77101": "DELIVERY WAS ATTEMPTED: INSUFFICIENT ADDRESS",
	"77102": "SHIPMENT REDIRECTED TO NEW ADDRESS",
	"77117": "SHIPMENT ON HOLD FOR RETURN OR DISPOSAL",
	"77222": "COD AMOUNT HAS BEEN REMITTED",
	"77123": "SHIPMENT DATA RECEIVED",
	"77169": "DEPARTED FROM FACILITY",
	"77170": "DELIVERY WAS ATTEMPTED: CLOSED PREMISES",
	"77171": "DELIVERY WAS ATTEMPTED: NO ONE AT HOME",
	"77172": "SHIPMENT ON HOLD FOR PAYMENT",
	"77173": "DELIVERY WAS ATTEMPTED",
	"77174": "RETURN SHIPMENT WAS SUCCESSFULLY DELIVERED",
	"77177": "ARRIVED AT FACILITY",
	"77178": "ARRIVED AT FACILITY",
	"77180": "DEPARTED FROM FACILITY",
	"77184": "PROCESSED AT DELIVERY FACILITY",
	"77206": "SHIPMENT PICKED UP",
	"77207": "DELIVERY RESCHDULED",
	"77208": "ENROUTE TO FACILITY",
	"77223": "COD AMOUNT HAS BEEN DEPOSITED",
	"77232": "RETURN SHIPMENT OUT FOR DELIVERY",
	"77234": "REJECT AFTER OPENING",
	"77236": "SHIPMENT HAS ARRIVED AT SERVICE POINT",
	"77239": "RETURN SHIPMENT BEING PROCESSED",
	"77240": "PAPER POD BEGIN PROCESSED",
	"77241": "PAPER POD HAS BEEN SUCCESSFULLY DELIVERED",
	"77243": "ITEM REPORTED MISSING",
	"77250": "RETURN INITIATED",
	"77272": "SHIPMENT CANCELLED BY CUSTOMER",
	"77273": "SHIPMENT ABANDONED BY CUSTOMER",
	"77298": "RETURN SHIPMENT ARRIVED AT FACILITY",
	"77300": "RETURN SHIPMENT HAS DEPART FACILITY",
	"77305": "SHIPMENT DATA EDITED",
	"77307": "RETURN SORTED TO DELIVERY FACILITY *",
	"77467": "RETURN PROCESSED AT DELIVERY FACILITY *",
	"77429": "SHIPMENT PICKED UP FAILED"
}
