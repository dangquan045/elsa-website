import logging

from django.http import HttpResponse

from api.models_cache import HtmlCacheKeys
from elsawebsite.utils import get_country
from elsawebsite.utils.s3 import set_cache_string, get_cache_string, is_exist
from helper.profile import create_cache_decorator_for_get_view

logger = logging.getLogger(__name__)


def elsa_render(request, response=None, ttl=None):
    path = request.path
    country = get_country(request)
    user_language = request.LANGUAGE_CODE
    cache_key = f"{path}__{country}__{user_language}"  # add date?
    if response:
        content = response.content
        set_cache_string(cache_key, content, ttl=ttl)
        # save cache keys for deleting later (path, cache_key)
        try:
            HtmlCacheKeys.save_key(path=path, key=cache_key)
        except:
            logger.exception('Save cache key failed!')
            pass
        return HttpResponse(content, content_type=None, status=response.status_code)
    else:
        by_pass_cache = request.GET.get('cache') == 'no'
        if by_pass_cache:
            return False
        if not is_exist(cache_key):
            return False
        content = get_cache_string(cache_key)
        return HttpResponse(content, content_type=None, status=None)


elsa_cache = create_cache_decorator_for_get_view(elsa_render, 1 * 60 * 60)  # cache 1 day
