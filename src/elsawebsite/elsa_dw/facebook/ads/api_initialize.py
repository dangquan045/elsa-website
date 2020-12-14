#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr
from elsawebsite import settings
from facebook_business.api import (
    FacebookAdsApi, FacebookSession
)

__all__ = "MarketingAPI"


@attr.s
class MarketingAPI:

    batch = attr.ib(default=None)
    app_id = settings.FB_ADS_APP_ID
    app_secret = settings.FB_ADS_APP_SECRET
    access_token = settings.FB_ADS_ACCESS_TOKEN

    def __attrs_post_init__(self):
        __session = FacebookSession(app_id=self.app_id,
                                    app_secret=self.app_secret,
                                    access_token=self.access_token,
                                    )
        __api = FacebookAdsApi(session=__session)
        self.batch = __api.new_batch()
        FacebookAdsApi.set_default_api(api_instance=__api)

    def __call__(self):
        FacebookAdsApi.get_default_api()
