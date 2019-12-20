from django.shortcuts import render
from django.views import View
from django.http import HttpResponseNotFound
from influencers.models import Influencer
import logging

logger = logging.getLogger(__name__)


class InfluencerView(View):
	def get(self, request, influencer_id):
		try:
			influencer = Influencer.objects.get(influencer_id=str(influencer_id))
			if influencer.country == 'VI':
				template = 'pages/misslan_template.html'
			elif influencer.country == 'JA':
				template = 'promo_campaigns/japan_template_newprice.html'
			elif influencer.country == 'IN':
				template = 'promo_campaigns/india_template.html'
			else:
				template = 'promo_campaigns/english_template_newprice.html'
			if influencer.discount_code == "HANASLEXIS":
				discount = "20%"
			else:
				discount = "0%"
			context = {
				"name": influencer.influencer_name,
				"discount_code": influencer.discount_code,
				"paypal_ID": influencer.paypal_id,
				"discount": discount
			}

			return render(request, template, context)

		except Exception as e:
			print("Failed to retrieve influencer. Error: %s" %e)
			logger.exception("Failed to retrieve influencer with id %s" % influencer_id)
			return HttpResponseNotFound('<h1>Page not found</h1>')
