#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import facebook_business

from .ads_info import FacebookAdsInfo
from .api_initialize import MarketingAPI

__all__ = ('MarketingAPI', 'FacebookAdsInfo')


assert facebook_business.__version__ >= "7.0.2", "Latest version should > 7.0.2, please upgrade to latest version!!!"
