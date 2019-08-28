from django.shortcuts import render
from django.views.generic import TemplateView
from django.views import View
from django.http import (HttpResponse, HttpResponseRedirect)
from django.utils import translation
from influencers.models import Influencer
from django.http import HttpResponse, HttpResponseNotFound
import logging

logger = logging.getLogger(__name__)

class Influencer(View):
	def get(self, request, influencer_id):
		try:
			influencer = Influencer.objects.get(influencer_id=influencer_id)
			if influencer.country == 'VI':
				template = 'pages/misslan_template.html'
			elif influencer.country == 'JA':
				template = 'promo_campaigns/japan_template_newprice.html'
			elif infleuncer.country == 'EN':
				templatre = 'promo_campaigns/english_template_newprice.html'

			context = {
				"name": influencer.name,
				"discount_code": influencer.discount_code,
				"paypal_ID": influencer.paypal_id
			}

			return render(request, template, context)

		except Exception as e:
			logger.debug("Failed to retrieve influencer with id %s" % influencer_id)
			return HttpResponseNotFound('<h1>Page not found</h1>')
