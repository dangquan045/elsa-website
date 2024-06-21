#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Quan Nguyen"
__maintainer__ = "Quan Nguyen"
__email__ = "quan.nguyen@elsanow.io"
__version__ = "6.0.0"


def lead_tracking_mapper(lead_dict_data):
    if not isinstance(lead_dict_data, dict):
        raise ValueError('lead_dict_data must be dict')

    deal_out_put = {
        # TODO: Check deal out put key
        "Phone_number": lead_dict_data.get("Phone", ""),
        "Email": lead_dict_data.get("Email", ""),
        "Package": lead_dict_data.get("Package", ""),
        "Package_sold": lead_dict_data.get("Package_Name", ""),
        "Promotions": lead_dict_data.get("Promotions", ""),
        "Discount_Code": lead_dict_data.get("Discount_Code", ""),
        "Discount_Code_Price": lead_dict_data.get("Discount_Code_Price", ""),
        "Lead_Source": lead_dict_data.get("Lead_Source", ""),
        "UTM_Source": lead_dict_data.get("UTM_Source", ""),
        "UTM_Medium_1": lead_dict_data.get("UTM_Medium_1", ""),
        "UTM_Campaign": lead_dict_data.get("UTM_Campaign", ""),
        "UTM_Content": lead_dict_data.get("UTM_Content", ""),
        "UTM_Term": lead_dict_data.get("UTM_Content", ""),
        "campaign_id": lead_dict_data.get("campaign_id", ""),
        "adset_id": lead_dict_data.get("adset_id", ""),
        "ads_id": lead_dict_data.get("ads_id", ""),
        "GCLID_Field": lead_dict_data.get("GCLID_Field", ""),
        "FBCLID_Field": lead_dict_data.get("FBCLID_Field", ""),
        "crm_lead_id": lead_dict_data.get("crm_lead_id", ""),
        "Pick_up_address_N_i_l_y_h_ng": lead_dict_data.get("Street", ""),
        "Ward_Ph_ng_X1": lead_dict_data.get("Ward", ""),
        "District_Qu_n_Huya_n": lead_dict_data.get("District", ""),
        "City_Th_nh_Ph": lead_dict_data.get("City_new, """)
    }

    return deal_out_put


def deal_tracking_mapper(deal_dict_data):
    if not isinstance(deal_dict_data, dict):
        raise ValueError('lead_dict_data must be dict')

    lead_out_put = {
        "Phone": deal_dict_data.get("Phone_number", ""),
        "Email": deal_dict_data.get("Email", ""),
        "Package_Name": deal_dict_data.get("Package_sold", ""),
        "Discount_Code": deal_dict_data.get("Discount_Code", ""),
        "Discount_Code_Price": deal_dict_data.get("Discount_Code_Price", ""),
        "Promotions": deal_dict_data.get("Promotions", ""),
        "UTM_Source": deal_dict_data.get("UTM_Source", ""),
        "UTM_Medium_1": deal_dict_data.get("UTM_Medium_1", ""),
        "UTM_Campaign": deal_dict_data.get("UTM_Campaign", ""),
        "UTM_Content": deal_dict_data.get("UTM_Content", ""),
        "UTM_Term": deal_dict_data.get("UTM_Content", ""),
        "campaign_id": deal_dict_data.get("campaign_id", ""),
        "adset_id": deal_dict_data.get("adset_id", ""),
        "ads_id": deal_dict_data.get("ads_id", ""),
        "GCLID_Field": deal_dict_data.get("GCLID_Field", ""),
        "FBCLID_Field": deal_dict_data.get("FBCLID_Field", ""),

    }

    return lead_out_put
