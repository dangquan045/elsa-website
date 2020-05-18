from django.conf import settings

DEBUG = settings.DEBUG

DHL_TEST_URL = settings.DHL_TEST_URL
DHL_PRODUCTION_URL = settings.DHL_PRODUCTION_URL

DHL_TEST_CLIENT_ID = settings.DHL_TEST_CLIENT_ID
DHL_TEST_API_PW = settings.DHL_TEST_API_PW

DHL_CLIENT_ID = settings.DHL_CLIENT_ID
DHL_API_PW = settings.DHL_API_PW

DHL_URL = DHL_TEST_URL if DEBUG else DHL_PRODUCTION_URL

LABEL_ENDPOINT = "/rest/v2/Label"
AUTHENTICATION_ENDPOINT = "/rest/v1/OAuth/AccessToken"
TRACKING_ENDPOINT = "/rest/v3/Tracking/"




