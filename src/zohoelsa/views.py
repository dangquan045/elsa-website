from django.conf import settings
from django.shortcuts import (redirect, render)
from django.views import View
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import LeadsFake


# Create your views here.
class LeadsFakeView(View):
    def __init__(self, **kwargs):
        self._model = LeadsFake
        self._template = 'vn/leads-fake.html'

    def process_paginator(self, leads_fake, page, page_size):
        paginator = Paginator(leads_fake, page_size)

        try:
            data = paginator.page(page)
        except PageNotAnInteger:
            data = paginator.page(1)
        except EmptyPage:
            data = paginator.page(paginator.num_pages)

        return data

    def get_leads_fake(self, request):
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 10)

        leads_fake = self._model.objects.all()

        if len(leads_fake) == 0:
            return []

        data = self.process_paginator(leads_fake, page, page_size)

        return data

    def get(self, request):
        context = {}
        leads_fake = self.get_leads_fake(request)
        context['leads_fake'] = leads_fake
        return render(request, self._template, context)

    def post(self, request):
        context = {}
        query = request.POST.get('query', '')
        leads_fake = self._model.objects.all()

        if 'NONZOHO' in query:
            leads_fake = leads_fake.filter(crmid_fake=query)
        elif '@' in query:
            leads_fake = leads_fake.filter(email=query)
        elif len(query) in [9, 10, 11]:
            leads_fake = leads_fake.filter(phone=query)

        context['leads_fake'] = self.process_paginator(leads_fake, 1, 20)
        context['query'] = query

        return render(request, self._template, context)
