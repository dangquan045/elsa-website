#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import pendulum
from hashlib import sha256
from facebook_business.adobjects.serverside.custom_data import CustomData
from facebook_business.adobjects.serverside.event import Event
from facebook_business.adobjects.serverside.event_request import EventRequest
from facebook_business.adobjects.serverside.user_data import UserData
from elsawebsite.elsa_dw.facebook.ads.api_initialize import MarketingAPI
from elsawebsite.utils.zoho_helpers import get_fb_ad_info

logger = logging.getLogger(__name__)


def postback_data_to_facebook_pixels(crm_id, phone, lead_source, status, sale_level, fbc, fbp, email, package, amount, payment_method,
                                     city, ad_id, user_agent, user_ip, module="Lead"):

    if lead_source in ["CB_MSG", "CB_RMK"]:
        event_name = "CB_Lead" if module == "Lead" else "CB_Deal"
    else:
        event_name = "WebConversion_Lead" if module == "Lead" else "WebConversion_Deal"

    campaign_id, campaign_name, adset_id, adset_name, ads_id, ads_name = get_fb_ad_info(ad_id)
    MarketingAPI()

    event: list = [
        Event(
            event_name=event_name,
            event_time=pendulum.now(tz='Asia/Ho_Chi_Minh').int_timestamp,
            user_data=UserData(
                fbc=fbc,
                fbp=fbp,
                email=sha256(email.lower().encode('utf-8')).hexdigest(),
                phone=sha256(str(phone).encode('utf-8')).hexdigest(),
                city=sha256(city.lower().encode('utf-8')).hexdigest(),
                client_ip_address=str(user_ip),
                client_user_agent=str(user_agent),

            ),
            custom_data=CustomData(
                custom_properties={
                    'crm_id': crm_id,
                    'payment_method': payment_method,
                    'package': package,
                    'amount': amount,
                    'crm_status': status,
                    'sale_level': sale_level,
                    'ads_id': ad_id,
                    'ads_name': adset_name,
                    'adset_id': adset_id,
                    'adset_name': adset_name,
                    'campaign_id': campaign_id,
                    'campaign_name': campaign_name,

                }
            ),
        )
    ]

    event_request = EventRequest(
        events=event,
        pixel_id=325175681738700,
    )

    event_request.execute()
    # logger.info(f"postback_data_to_facebook_pixels:: {event}")
