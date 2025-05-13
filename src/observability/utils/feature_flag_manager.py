from django.conf import settings

def str_to_bool(s):
    return s.lower() in ['true', '1', 't', 'y', 'yes']

# Use env var for feature flags now until we have a better feature flag system
def is_signoz_enabled() -> bool:
    return str_to_bool(settings.SIGNOZ_ENABLED)

def is_sentry_enabled() -> bool:
    return str_to_bool(settings.SENTRY_ENABLED)
