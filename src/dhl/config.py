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
					"shipmentID": None,#"2TH15107346524631", #crm_id
					"packageDesc": None,#"PKG_desc",
					"totalWeight": 1,
					"totalWeightUOM": "G",
					"dimensionUOM": "cm",
					"height": 120.0,
					"length": 5.0,
					"width": 0.0,
					"productCode": "PDE",
					"codValue": None, #client_info['amount']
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
	"71005": "SUBMITTED",
	"77015": "PROCESSED AT FACILITY",
	"77169": "DEPARTED FROM FACILITY",
	"77178": "ARRIVED AT FACILITY",
	"77090": "OUT FOR DELIVERY",
	"77098": "DELIVERY WAS REFUSED",
	"77171": "DELIVERY WAS ATTEMPTED: NO ONE AT HOME",
	"77093": "SUCCESSFULLY DELIVERED",
	"77222": "COD AMOUNT HAS BEEN REMITTED",
	"77123": "SHIPMENT DATA RECEIVED"
}
