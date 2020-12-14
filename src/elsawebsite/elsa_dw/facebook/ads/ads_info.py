#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

from typing import Dict, Tuple, Any, Union, Iterator

from facebook_business.adobjects.ad import Ad
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.adset import AdSet
from facebook_business.adobjects.adspixel import AdsPixel
from facebook_business.adobjects.campaign import Campaign

from .api_initialize import MarketingAPI


class FacebookAdsInfo(MarketingAPI):

    @staticmethod
    def get_campaign_list_from_account(account_id,
                                       params):
        """
        Return iterator over Campaign's associated with account_id.
        :param account_id: Facebook Ad Account ID
        :param params: A mapping of request parameters where a key is the parameter name nad its value is a string or
                        an object which can be JSON=encoded.
        :return: Iterator
        """
        cursors = AdAccount(f'act_{account_id}').get_campaigns(
            fields=[
                Campaign.Field.id,
                Campaign.Field.name,
                Campaign.Field.objective,
                Campaign.Field.status,
            ],
            params=params
        )

        return cursors.__iter__()

    @staticmethod
    def get_ads_list_from_campaign(campaign_id):
        cursors = Campaign(campaign_id).get_ads(fields=['id', 'name', 'status', 'adset_id', 'campaign_id'])

        return cursors

    @staticmethod
    def get_adset_list_from_account(account_id: Union[str, int, AdAccount],
                                    params: dict = None) -> Iterator:
        """
        Returns iterator over AdSet's associated with account_id.
        :param account_id: Facebook Ad Account ID
        :param params: A mapping of request parameters where a key is the parameter name nad its value is a string or
                        an object which can be JSON=encoded.
        :return: Iterator
        """
        cursors = AdAccount(f'act_{account_id}').get_ad_sets(
            fields=[
                AdSet.Field.id,
                AdSet.Field.name,
                AdSet.Field.status,
                AdSet.Field.campaign_id,
                AdSet.Field.campaign_spec,
            ],
            params=params
        )

        return cursors.__iter__()

    @staticmethod
    def get_ads_list_from_account(account_id: Union[str, int, AdAccount],
                                  params: dict = None) -> Iterator:
        """
        Return iterator over Ad's associated with account_id.
        :param account_id: Facebook Ad Account ID
        :param params: A mapping of request parameters where a key is the parameter name nad its value is a string or
                        an object which can be JSON=encoded.
        :return: Iterator
        """
        cursors = AdAccount(f'act_{account_id}').get_ads(
            fields=[
                Ad.Field.id,
                Ad.Field.name,
                Ad.Field.status,
                Ad.Field.created_time,
                Ad.Field.adset_id,
                Ad.Field.campaign_id,
            ],
            params=params
        )

        return cursors

    @staticmethod
    def get_ads_pixels_list_from_account(account_id: Union[str, int, AdAccount],
                                         params: dict = None) -> Iterator:
        """
        Return iterator over Pixels's associated with account_id.
        :param account_id: Facebook Ad Account ID
        :param params: A mapping of request parameters where a key is the parameter name nad its value is a string or
                        an object which can be JSON=encoded.
        :return: Iterator
        """
        cursors = AdAccount(f'act_{account_id}').get_ads_pixels(
            fields=[
                AdsPixel.Field.id,
                AdsPixel.Field.name,
            ],
            params=params
        )

        return cursors.__iter__()

    @staticmethod
    def get_leads_from_ad_id(ad_id: str, fields: list, params: dict):
        """
        Returns all the leads associated with the Ad
        """
        cursors = Ad(ad_id).get_leads(fields=fields, params=params)

        return cursors

    @staticmethod
    def _extract_cursors(cursors):
        return {str(cursors['id']): cursors['name']}

    def get_ad_info_from_ad_id(self, ad_id) -> Tuple[
            Dict[str, Any], Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
        ad_id = Ad(ad_id)
        cursors = ad_id.api_get(fields=['account_id', 'campaign_id', 'adset_id', 'name'])

        account_info = self._extract_cursors(AdAccount(f"act_{(cursors['account_id'])}").api_get(
            fields=[AdAccount.Field.id, AdAccount.Field.name]))

        campaign_info = self._extract_cursors(Campaign(cursors['campaign_id']).api_get(
            fields=[Campaign.Field.id, Campaign.Field.name]))

        adset_info = self._extract_cursors(AdSet(cursors['adset_id']).api_get(
            fields=[AdSet.Field.id, AdSet.Field.name]))

        return account_info, campaign_info, adset_info, self._extract_cursors(cursors=cursors)

    @staticmethod
    def get_campaign_info(campaign_id):
        campaign_id = Campaign(campaign_id)
        cursors = campaign_id.api_get(fields=['account_id', 'name', 'objective'])

        return {str(cursors['id']): {'name': cursors['name'],
                                     'objective': cursors['objective']
                                     }}

# TODO: - Create function to monitor campaign objective for each ad account
