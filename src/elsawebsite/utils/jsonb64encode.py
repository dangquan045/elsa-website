import base64
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def json2b64(json_data):
    return base64.b64encode(json.dumps(json_data).encode('utf-8')).decode('utf-8')


def b642json(b64string):
    return json.loads(base64.b64decode(b64string.encode('utf-8')).decode('utf-8'))


GET_GG_SERVICE_ACCOUNT_JSON = {}
try:
    GET_GG_SERVICE_ACCOUNT_JSON = b642json(settings.GG_SERVICE_ACCOUNT)
except:
    logger.exception('GET_GG_SERVICE_ACCOUNT_JSON')
