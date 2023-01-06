import json
import logging
from datetime import datetime

from django.conf import settings
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db import IntegrityError
from django.http import HttpResponseNotFound, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from api.models_cache import HtmlCacheKeys
from configuration.data import get_elsa_info
from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.landing_views import BaseLandingView
from elsawebsite.utils import s3
from elsawebsite.utils.template_cache import elsa_cache
from elsawebsite.utils.website import get_country, set_lang, get_browser_lang
from .models import PageConfig

logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


@elsa_cache
class SALandingPage(BaseLandingView):
    lang_by_country = {
        # 'VN': 'vi',
        # 'JP': 'ja',
        # 'IN': 'ih',  # India
        # 'EN': 'en',  # Global
        'US': 'en',
        # 'ID': 'id',  # Indonesia
        # 'TH': 'th',
        # 'BR': 'br',
        # 'ES': 'es',
    }

    def get_language_code(self, request, country):
        return self.lang_by_country.get(country, request.LANGUAGE_CODE)

    def get(self, request, url_id):
        try:
            config = PageConfig.objects.get(
                url_id=str(url_id)
            )
            if not config.active:
                raise ValueError('Inactive url!')
            today = timezone.now().date()
            if today < config.effective.date() or today > config.expire.date():
                return JsonResponse(status=404, data={'message': 'Promotion ended or not started'})
                # raise ValueError(f'Inactive url! {today}, {config.effective} {config.expire}')
            if today >= datetime.strptime(config.info.get('countdown_end_date'), '%m/%d/%Y').date():
                distance_status = 0
            else:
                distance_status = 1
            # print(f'[ip_country] {get_country(request)} [LANGUAGE_CODE] {request.LANGUAGE_CODE}')
            country = request.GET.get('_country_') or config.info.get('country') or get_country(request)
            user_language = request.GET.get('_lang_') or request.LANGUAGE_CODE or config.info.get('lang')
            try:
                if user_language:
                    set_lang(request, lang=user_language)
                else:
                    # user_language = set_language_on_ip(request)
                    user_language = get_browser_lang(request)
            except:
                logging.exception("set lang")
            packages = config.info.get('pricing_boxes_setting')
            ROTW = config.info.get('price_discount_code', {}).get('ROTW')  # rest of the world
            self.prefix = config.info.get('price_discount_code', {}).get(country, ROTW)
            if not self.prefix:
                self.prefix = config.info.get('default_discount_code')
            if not self.prefix:
                raise ValueError('Missing price setting!')
            context = {
                'elsa_info': get_elsa_info(),
                'environ': settings.ENVIRON,
                'info': config.info,
                'package_count': len(packages),
                'country': country,
                'lang': user_language,
                'distance_status': distance_status,
                'content': config.info.get('content').get(user_language, {}),
                'discount_code': self.prefix,
                'lead_source': config.info.get('lead_source', 'Growth'),
                'web_tracking_lead_source': config.info.get('lead_source', 'Growth'),
            }
            return JsonResponse(context)
        except PageConfig.DoesNotExist:
            logging.warning("Failed to retrieve page with id %s" % url_id)
            return JsonResponse(status=404, data={'message': 'Page not found'})
        except Exception as e:
            logging.exception("Failed to retrieve page with id %s" % url_id)
            if str(e) == 'Missing price setting!':
                return JsonResponse(status=404, data={'message': 'Missing price setting'})
            return JsonResponse(status=404, data={'message': 'Page not found'})


class ConfigEdit(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'info', 'codes']
    _template = 'speech_analyzer/edit_form_dlp_config.html'

    def get(self, request, _id):
        context = {
            'title': 'Edit landing page',
            'description': '',
            'keys': self.keys,
            'environ': settings.ENVIRON,
        }
        try:
            rows = self._models.objects.get(id=_id)
        except:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        context['rows'] = rows

        return render(request, self._template, context)

    def post(self, request, _id):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        data['codes'] = data['codes']

        try:
            self._models.objects.update_or_create(defaults=data, id=_id)
            self.clear_cache(f"/sa/{data.get('url_id')}/")
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': _id}), content_type='application/json', status=200)

    @staticmethod
    def clear_cache(path):
        # 1 path have many cache keys
        keys = HtmlCacheKeys.get_keys(path)
        for key in keys:
            try:
                s3.del_cache_key(key)
            except Exception as ee:
                logger.warning(f'del cache keys {ee}')


class ConfigDuplicate(ConfigEdit):
    def post(self, request, _id):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        data['codes'] = data['codes']

        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class ConfigAdd(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'info', 'codes']
    _template = 'speech_analyzer/edit_form_dlp_config.html'

    def get(self, request):
        context = {
            'title': 'Create landing page',
            'description': '',
            'keys': self.keys,
        }

        return render(request, self._template, context)

    def post(self, request):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        data['codes'] = data['codes']

        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class ConfigTool(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'created']
    _template = 'speech_analyzer/list_items.html'
    edit_url = 'edit/'
    add_url = 'new/'
    dup_url = 'dup/'

    def query(self):
        return self._models.objects.all()

    def process_paginator(self, rows, page, page_size):
        paginator = Paginator(rows, page_size)

        try:
            data = paginator.page(page)
        except PageNotAnInteger:
            data = paginator.page(1)
        except EmptyPage:
            data = paginator.page(paginator.num_pages)

        return data

    def get_rows(self, request):
        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 100)
        rows = self.query().values('id', *self.keys).order_by('created')

        if len(rows) == 0:
            return []

        data = self.process_paginator(rows, page, page_size)

        return data

    def get(self, request):
        context = {
            'title': 'Speech Analyzer landing pages',
            'description': 'List of landing page configurations',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Search url ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
        }
        rows = self.get_rows(request)
        context['rows'] = rows

        return render(request, self._template, context)

    def post(self, request):
        context = {
            'title': 'Speech Analyzer landing pages',
            'description': 'List of landing page configurations',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Seach url ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
        }
        query = request.POST.get('query', '')
        rows = self.query()
        rows = rows.filter(url_id=query)
        rows = rows.values(*self.keys).order_by('created')
        context['rows'] = self.process_paginator(rows, 1, 100)

        return render(request, self._template, context)

    @staticmethod
    def get_item(obj, field_name):
        try:
            return obj[field_name]
        except (TypeError, KeyError):
            return getattr(obj, field_name)
