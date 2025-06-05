import json
import logging
import sys
import time

import requests
import sentry_sdk

# logging.basicConfig(
#     format='%(asctime)s.%(msecs)03d (%(process)5d) %(levelname)-7s [%(name)s:%(lineno)d] %(message)s %(request_data)s',
#     datefmt='%Y-%m-%dT%H:%M:%S'
# )
from django.conf import settings
from observability.utils import feature_flag_manager
from observability.otel import start_span, capture_exception
from logs.context import get_logger, ctx_scope, ctx_request, ctx_ip, ctx_user, ctx_slack, ctx_logger
from logs.models import LogEvent


def log_slack(level, message, extra, exp: Exception = None):
    # payment/non-payment/client-payment/client-nonpayment
    channel = ctx_slack.get() or 'server'
    attachments = [{
        'title': 'ELSA Website log',
        'color': 'danger' if level >= logging.ERROR else 'warning',
        'fields': [
            {
                "title": "Scope",
                "value": ctx_scope.get(),
                "short": True,
            },
            {
                "title": "Extra",
                "value": json.dumps(extra),
                "short": True,
            },
            {
                "title": "User",
                "value": ctx_user.get(),
                "short": True,
            },
            {
                "title": "IP",
                "value": ctx_ip.get(),
                "short": True,
            },
        ],
    }, {
        'color': 'danger',
        'text': message,
        'link_names': True,
        'ts': time.time(),
    }]
    data = {
        'payload': json.dumps({'main_text': message, 'attachments': attachments}),
    }

    webhook_url = settings.LOG_SLACK_WEBHOOK_URLS.get(channel)
    if webhook_url:
        r = requests.post(webhook_url, data=data)
        print(r.status_code, r.text)


def log_db(level, message, extra, exp: Exception = None):
    LogEvent.new(
        user=ctx_user.get(),
        ip=ctx_ip.get(),
        scope=ctx_scope.get(),
        logger=ctx_logger.get(),
        request=ctx_request.get(),
        level=level,
        message=message,
        extra=extra
    )


def log_console(level, message, extra, exp: Exception = None):
    if 'message' in extra:
        del extra['message']
    if ctx_logger.get():
        logger = get_logger(ctx_logger.get(), extra)
        logger.log(level, message, extra=extra)
    else:
        logging.log(level, message, extra=extra)


def log_sentry(level, message, extra, exp: Exception = None):
    with sentry_sdk.push_scope() as scope:
        try:
            scope.set_tag('scope', ctx_scope.get())
            scope.set_tag('ip', ctx_ip.get())
            scope.set_tag('logger', ctx_logger.get())
        except:
            # No ctx
            pass
        if extra:
            scope.set_extra("extra", extra)
        scope.set_level(level)
        sentry_sdk.capture_message(message, level=level_string.get(level, 'info'))


def log_signoz(level, message, extra, exp: Exception = None):
    # with start_span('logger', 'log_event', f'Log level: {level}') as span:
    #     if span:
    #         print('log_signoz', level, message, extra)
    #         span.set_attribute('level', level_string.get(level, 'info'))
    #         span.set_attribute('message', message)
    #         if extra:
    #             for k, v in extra.items():
    #                 span.set_attribute(f'log.extra.{k}', v)

    if exp:
        capture_exception(exp)

level_string = {
    logging.CRITICAL: 'critical',
    logging.ERROR: 'error',
    logging.WARNING: 'warning',
    logging.DEBUG: 'debug'
}


class ELSALog:
    def log(self, level, message, extra={}, db=False, console=True, slack=False, sentry=None, signoz=None, exp: Exception = None):
        if sentry is None:
            sentry = feature_flag_manager.is_sentry_enabled()
        if signoz is None:
            signoz = feature_flag_manager.is_signoz_enabled()

        message = f'[{level}] {message}'

        try:
            cl, exc, tb = sys.exc_info()
            if tb:
                extra['errorline'] = tb.tb_lineno
            extra['errormessage'] = str(exc)
        except:
            logging.exception('ELSALog add error lineno')

        log_methods = [
            (db, log_db),
            (console, log_console),
            (sentry, log_sentry),
            (slack, log_slack),
            (signoz, log_signoz),
        ]

        for enabled, method in log_methods:
            if enabled:
                try:
                    method(level, message, extra, exp)
                except Exception as e:
                    logging.exception(f'ELSALog {method.__name__} function.\n {str(e)}')

    def warning(self, *args, **kwargs):
        self.log(logging.WARNING, *args, **kwargs)

    def error(self, *args, **kwargs):
        self.log(logging.ERROR, *args, **kwargs)

    def debug(self, *args, **kwargs):
        self.log(logging.DEBUG, *args, **kwargs)

    def critical(self, *args, **kwargs):
        self.log(logging.CRITICAL, *args, **kwargs)
