import os

DEBUG = os.environ.get("ELSA_STAGE", "development") == "development"

DHL_TEST_URL = "https://sandbox.dhlecommerce.asia"
DHL_PRODUCTION_URL = "https://api.dhlecommerce.dhl.com"

LABEL_ENDPOINT = "/rest/v2/Label"
AUTHENTICATION_ENDPOINT = "/rest/v1/OAuth/AccessToken"
TRACKING_ENDPOINT = "/rest/v3/Tracking/"

DHL_URL = DHL_PRODUCTION_URL

DHL_TEST_CLIENT_ID = "MTM4MDQyNTM1MQ=="
DHL_TEST_API_PW = "MjAzMDI5MTU"

DHL_CLIENT_ID = "LTE4NjQ0MDQ5NjY="
DHL_API_PW = "MjAzMDI5MTU"
