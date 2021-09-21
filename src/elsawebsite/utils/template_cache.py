from django.http import HttpResponse
from django.template import loader

from elsawebsite.utils import get_country
from elsawebsite.utils.s3 import set_cache_string, get_cache_string, is_exist
from helper.profile import create_cache_decorator_for_get_view


def elsa_render(request, response=None, ttl=None):
    path = request.path
    country = get_country(request)
    user_language = request.LANGUAGE_CODE
    cache_key = f"{path}__{country}__{user_language}"
    if response:
        content = response.content
        set_cache_string(cache_key, content, ttl=ttl)
        # TODO: save cache keys for delete later (path, cache_key)
        return HttpResponse(content, content_type=None, status=response.status_code)
    else:
        by_pass_cache = request.GET.get('cache') == 'no'
        if by_pass_cache:
            return False
        if not is_exist(cache_key):
            return False
        content = get_cache_string(cache_key)
        return HttpResponse(content, content_type=None, status=None)


elsa_cache = create_cache_decorator_for_get_view(elsa_render, 2 * 60 * 60)
