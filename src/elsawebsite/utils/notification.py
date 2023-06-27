import json
import logging
import time

import requests

logger = logging.getLogger(__name__)
memory_count = {}


def backend_notification(url_path, status_code, message=''):
    try:
        if url_path in memory_count:
            delta = round(time.time()) - memory_count['url_path'] + 10
        else:
            delta = 0

        logger.warning(f'Notification on backend services: --url {url_path} --status {status_code} --message {message}')
        if delta > 60 * 3 or delta == 0:
            memory_count['url_path'] = round(time.time())
            notify(url_path, status_code, message=message)
    except:
        logger.exception('Website notification on user/voucher services')


def notify(url_path, status_code, message=''):
    # pandora
    webhook_url = 'https://hooks.slack.com/services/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'
    # construct slack attachment detail fields
    attachments = [
        {
            'title': 'Website notification on user/voucher services @Lam Tran',
            'color': 'danger',
            'fields': [
                {
                    "title": "Services",
                    "value": url_path,
                    "short": True,
                },
                {
                    "title": "Level",
                    "value": 'ERROR',
                    "short": True,
                },
                {
                    "title": "Status Code",
                    "value": status_code,
                    "short": True,
                },
                {
                    "title": "Message",
                    "value": message,
                    "short": True,
                }
            ],
        },

    ]
    # construct main text

    main_text = f'Error at {time.strftime("%A, %d %b %Y %H:%M:%S +0000", time.gmtime())}'
    data = {
        'payload': json.dumps({'main_text': main_text, 'attachments': attachments}),
    }
    r = requests.post(webhook_url, data=data)
    pass


def notify_stakeholder(slack_hook, subject='', message='', at_channel=True):
    # construct slack attachment detail fields
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": subject
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f'<!channel|channel> {message}' if at_channel else message
            }
        }
    ]
    # construct main text

    main_text = f'Website notification <!channel|channel>'
    data = {
        'payload': json.dumps({'text': main_text, 'blocks': blocks}),
    }
    r = requests.post(slack_hook, data=data)
    print(r.text)
