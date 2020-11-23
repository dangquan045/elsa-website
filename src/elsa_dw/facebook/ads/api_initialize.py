#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"


import attr
from dynaconf import Dynaconf
from facebook_business.api import (
    FacebookAdsApi, FacebookSession
)

__all__ = "MarketingAPI"

fb_settings = Dynaconf(envvar_prefix="FB_ADS", load_dotenv=True)


@attr.s
class MarketingAPI:

    batch = attr.ib(default=None)
    app_id = fb_settings('APP_ID')
    app_secret = fb_settings('APP_SECRET')
    access_token = fb_settings('ACCESS_TOKEN')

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
