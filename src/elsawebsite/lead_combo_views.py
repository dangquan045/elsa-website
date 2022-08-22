# import json
# import logging
# import re
# import uuid
# from urllib.parse import urlparse
#
# from django.conf import settings
# from django.http import HttpResponse, JsonResponse
#
# from combo.models import Combo
# from elsawebsite.baseviews import BaseLeadView, MultiMembership
# from elsawebsite.utils import payment_portal
# logger = logging.getLogger(__name__)
#
#
# # new payment template or make new APIs cover old APIs then migrate old APIs in the current template to new APIs
#
#
# class ComboInject(BaseLeadView):
#     def get_combo_membership(self, request):
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#         currency = request.POST.get('currency', 'vnd')
#
#         membership = request.POST.get('membership')
#         membership_dict_raw = request.POST.get('membership_dict')
#         combo_id = request.POST.get('combo_id')
#         combo = None
#         membership_dict = None
#         if combo_id:
#             combo = Combo.get_combo_by_id(combo_id)
#         if not combo:
#             if not membership and membership_dict_raw:
#                 try:
#                     membership_dict = json.loads(membership_dict_raw)
#                     membership = MultiMembership.join_memberships(membership_dict)
#                 except:
#                     logger.warning(f'incorrect membership_dict_raw format {membership_dict_raw} from {request.path}')
#             membership = membership or 'lifetime_membership'
#
#         if not combo:
#             order_description, amount_order = self.get_first_discount_amount_and_description(membership,
#                                                                                              discount_code=discount_code,
#                                                                                              currency=currency)
#         else:
#             order_description, amount_order = combo.get_total_info()
#
#         return {
#             'combo': combo,
#             'membership': membership,
#             'order_description': order_description,
#             'amount_order': amount_order,
#             'membership_dict': membership_dict,
#         }
#
#
# class ComboAjaxPayment(ComboInject):
#     def post(self, request):
#         email = request.POST.get('email', '')
#         name = request.POST.get('name', '')
#         phone = request.POST.get('phone', '')
#         lead_source = request.POST.get('lead_source', '')
#         web_tracking_lead_source = request.POST.get('web_tracking_lead_source', lead_source)
#         facebook_adset = request.POST.get('facebook_adset', '')
#         discount_code = request.POST.get('discount_code', self.prefix_default)
#
#         gclid_field = request.POST.get('gclid_field', '')
#
#         utm_source = request.POST.get('source', '')
#         utm_campaign = request.POST.get('campaign', '')
#         utm_content = request.POST.get('content', '')
#         utm_term = request.POST.get('term', '')
#
#         currency = request.POST.get('currency', 'vnd')
#         _ = self.get_combo_membership(request)
#         combo = _['combo']
#         membership = _['membership']
#         membership_dict = _['membership_dict']
#         order_description = _['order_description']
#         amount_order = _['amount_order']
#         if not combo and not self.validate_membership(membership, membership_dict=membership_dict):
#             return HttpResponse(json.dumps({'record_id': '', 'error': 'incorrect membership'}),
#                                 content_type='application/json')
#
#         new_param = {
#             'campaign_id': request.POST.get('campaign_id'),
#             'adset_id': request.POST.get('adset_id'),
#             'ads_id': request.POST.get('ad_id'),
#             'Amount': amount_order,
#             'Package_Name': order_description.upper(),
#         }
#         order_info = {
#             'Lead_source': lead_source,
#             'Discount_Code': discount_code,
#             'Amount': amount_order,
#             'Package': membership,
#             'quantity_package': membership,
#             'amount_dict': self.get_amount_dict(membership, discount_code=discount_code, currency=currency),
#             'Package_Name': order_description.upper(),
#             'Currency': currency.upper(),
#         }
#         if combo:
#             new_param['Combo'] = combo.combo_name
#             new_param['combo_id'] = combo.id
#             order_info['Combo'] = combo.combo_name
#             order_info['combo_id'] = combo.id
#         email = settings.DEFAULT_USER_EMAIL if not re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)",
#                                                             email) else email
#         validate_info = self.validate_form(phone, name)
#         if not validate_info['status']:
#             return JsonResponse({
#                 'validate_status': validate_info['status'],
#                 'message': validate_info['message']
#             })
#         logger.info(
#             "{} purchased {} from {} through facebook_adset {} with discount_code {}. Campaign: {}".format(email,
#                                                                                                            membership,
#                                                                                                            utm_source,
#                                                                                                            facebook_adset,
#                                                                                                            discount_code,
#                                                                                                            utm_campaign))
#
#         lead = self.check_phone_submit(phone, lead_source)
#         if lead:
#             self.update_lead_package(lead, membership, order_info=order_info)
#             return HttpResponse(json.dumps({'record_id': lead.CRMID}), content_type='application/json')
#             # save lead to database
#         lead = self.create_lead_database(name, phone, email, lead_source, membership,
#                                          facebook_adset, utm_source, utm_campaign, utm_content, utm_term,
#                                          gclid_field, **new_param)
#         try:
#             search = request.POST.get('search', self.get_referrer(request))
#             query_dict = self.search_to_json(search)
#             post_data = request.POST.dict()
#
#             cookie = request.COOKIES
#             cookie["user_agent"] = request.META.get("HTTP_USER_AGENT", "")
#             cookie["user_ip"] = request.META.get("REMOTE_ADDR", "")
#
#             crm_id = self.create_lead_crm(name, phone, email, lead_source, membership,
#                                           post_data=post_data, query_dict=query_dict, order_info=order_info,
#                                           cookie=cookie)
#             if web_tracking_lead_source:
#                 self.save_web_tracking_lead_source(crm_id, web_tracking_lead_source,
#                                                    query_dict=self.get_query_dict(request),
#                                                    cookie=request.COOKIES)
#
#             lead.CRMID = crm_id
#             try:
#                 lead.save()
#             except:
#                 pass
#             return HttpResponse(json.dumps({'record_id': crm_id}), content_type='application/json')
#         except:
#             logger.exception('Add new lead to crm fail')
#             return HttpResponse(json.dumps({'record_id': ''}), content_type='application/json')
#
#
# class ComboPayooForm(ComboInject):
#     http_method_names = ['get']
#     get_api = 'gen payoo params form'
#
#     def get(self, request):
#         email = request.GET.get('email', '')
#         record_id = request.GET.get('record_id', '')
#         name = request.GET.get('name', '')
#         phone = request.GET.get('phone', '')
#         discount_code = request.GET.get('discount_code', '')
#         _type = request.GET.get('type', 'LEAD')
#         lead_source = request.GET.get('lead_source', '')
#
#         _ = self.get_combo_membership(request)
#         combo = _['combo']
#         membership = _['membership']
#         membership_dict = _['membership_dict']
#         order_description = _['order_description']
#         amount_order = _['amount_order']
#         combo_id = False
#         if combo:
#             combo_id = combo.id
#         if not combo and not self.validate_membership(membership, membership_dict=membership_dict):
#             return HttpResponse(json.dumps({'record_id': '', 'error': 'incorrect membership'}),
#                                 content_type='application/json')
#
#         if not record_id:
#             record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
#         parsed_url = urlparse(request.META.get('HTTP_REFERER', 'Direct'))
#         return HttpResponse(json.dumps(
#             payment_portal.generate_payoo_params(amount_order,
#                                                 order_description, membership, name, phone,
#                                                 email, record_id, discount_code, data_type=_type,
#                                                 lead_source=lead_source,
#                                                 domain=f'{parsed_url.scheme}://{parsed_url.netloc}',
#                                                 combo=combo_id)
#                                        ), content_type='application/json')