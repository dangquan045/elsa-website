from django.conf import settings
from django.shortcuts import render
from elsawebsite.landing_views import VN_AFFILIATE_PAYMENT, BaseLandingView
from elsawebsite.utils import set_lang, get_country, set_language_on_ip


class AmbassadorView(BaseLandingView):
	get_template = 'vn/new_index_to_discount_affiliate-new.html'
	lead_source = settings.AMBASSADOR
	payment_url = '/payment/new-payment'
	prefix = 'INFEN'
	prefixes = {
		'VN': 'INFVN',
		# 'EN': 'INFEN',  # Global
		'BR': 'INFBR',
		'US': 'INFUS',
	}
	memberships = ("lifetime_membership", "one_year_credit", "three_months_credit", "one_month_credit")
	memberships_country = {
		# 'EN': memberships,  # Global
		'BR': memberships,
	}
	url = '/inf'
	extra_param = {
		"show_lang": False
	}
	templates = {
		# 'en': get_template,  # Global
		'br': 'vn/new_index_to_discount_br-new.html',  # Brazil
	}

	def _get_template(self, request):
		lang = request.LANGUAGE_CODE.lower()
		return self.templates.get(lang, self.get_template)

	def _get_memberships(self, request):
		country = request.GET.get('_country_', get_country(request))
		return self.memberships_country.get(country, self.memberships)

	def get_discount_code(self, request):
		discount_code = request.GET.get('discount_code')
		if discount_code:
			return discount_code
		country = request.GET.get('_country_', get_country(request))
		return self.prefixes.get(country, self.prefix)

	def get_lead_source(self, request, *args, **kwargs):
		amb_id = kwargs.get('ambassador_id')
		return f'{self.lead_source}_{amb_id}'
