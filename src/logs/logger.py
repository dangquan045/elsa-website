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

from logs.context import get_logger, ctx_scope, ctx_request, ctx_ip, ctx_user, ctx_slack, ctx_logger
from logs.models import LogEvent


def log_slack(level, message, extra):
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


def log_db(level, message, extra):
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


def log_console(level, message, extra):
    if 'message' in extra:
        del extra['message']
    if ctx_logger.get():
        logger = get_logger(ctx_logger.get(), extra)
        logger.log(level, message, extra=extra)
    else:
        logging.log(level, message, extra=extra)


def log_sentry(level, message, extra):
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
        sentry_sdk.capture_message(message, level=level, scope=scope)


level_string = {
    logging.CRITICAL: 'critical',
    logging.ERROR: 'error',
    logging.WARNING: 'warning',
    logging.DEBUG: 'debug'
}


class ELSALog:
    def log(self, level, message, extra={}, db=False, console=True, sentry=True, slack=False):
        print('slack', slack)
        message = f'[{level}] {message}'
        try:
            cl, exc, tb = sys.exc_info()
            if tb:
                extra['errorline'] = tb.tb_lineno
            extra['errormessage'] = str(exc)
        except:
            logging.exception('ELSALog add error lineno')
        with sentry_sdk.push_scope() as scope:
            
            try:
                scope.set_tag('user', ctx_user.get())
            except:
                # No user
                pass
            try:
                scope.set_tag('scope', ctx_scope.get())
                scope.set_tag('ip', ctx_ip.get())
                scope.set_tag('logger', ctx_logger.get())
            except:
                # No ctx
                pass
            if extra:
                scope.set_extra("extra", extra)
            scope.set_level(level_string.get(level, 'info'))

            if db:  # log payment should be saved to db so it is easy to retrieve and re-run
                try:
                    log_db(level, message, extra)
                except:
                    logging.exception('ELSALog log_db function')
            if console:
                try:
                    log_console(level, message, extra)
                except:
                    logging.exception('ELSALog log_console function')
            if sentry and level < logging.ERROR:
                try:
                    sentry_sdk.capture_message(message, level=level_string.get(level, 'info'), scope=scope)
                except:
                    logging.exception('ELSALog log_sentry function')
            if slack:
                try:
                    log_slack(level, message, extra)
                except:
                    logging.exception('ELSALog log_slack function')

    def warning(self, *args, **kwargs):
        self.log(logging.WARNING, *args, **kwargs)

    def error(self, *args, **kwargs):
        self.log(logging.ERROR, *args, **kwargs)

    def debug(self, *args, **kwargs):
        self.log(logging.DEBUG, *args, **kwargs)

    def critical(self, *args, **kwargs):
        self.log(logging.CRITICAL, *args, **kwargs)
