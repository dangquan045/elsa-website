from django.conf import settings
from elsawebsite.landing_views import LandingPageByCountry
from elsawebsite.utils.template_cache import elsa_cache


@elsa_cache
class AmbassadorView(LandingPageByCountry):
	get_template = 'vn/new_index_to_discount_affiliate-new.html'
	lead_source = settings.AMBASSADOR
	payment_url = '/payment/new-payment'
	prefix = 'AMBEN'
	prefixes = {
		'VN': 'AMBVN',
		# 'EN': 'INFEN',  # Global
		'IN': 'AMBIN',
		'BR': 'AMBBR',
		'US': 'AMBUS',
	}
	memberships = ("lifetime_membership", "one_year_credit", "three_months_credit", "one_month_credit", "lifetime_membership_bundle_elsa_pre_pro", "one_year_credit_bundle_elsa_pre_pro" "three_months_credit_bundle_elsa_pre_pro")
	memberships_country = {
		# 'EN': memberships,  # Global
		'BR': memberships,
	}
	url = '/amb'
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

	def get_lead_source(self, request, *args, **kwargs):
		amb_id = kwargs.get('ambassador_id')
		return f'{self.lead_source}_{amb_id}'
