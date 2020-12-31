#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import os
import socket

from apscheduler.schedulers.background import BackgroundScheduler
from elsawebsite.utils.zoho_helpers import push_email_blacklist_to_redis
from .token_handler import TokenHandler

logging.basicConfig()
logging.getLogger('apscheduler').setLevel(logging.WARNING)

sched = BackgroundScheduler(
    {
        'apscheduler.executors.default': {
            'class': 'apscheduler.executors.pool:ThreadPoolExecutor',
            'max_workers': '20'
        },
        'apscheduler.executors.processpool': {
            'type': 'processpool',
            'max_workers': '5'
        },
        'apscheduler.jobstores.memory': {
            'class': 'apscheduler.jobstores.memory:MemoryJobStore',
        },
        'apscheduler.job_defaults.coalesce': 'False',
        'apscheduler.job_defaults.max_instances': '2',
        'apscheduler.timezone': 'UTC',
    }
)

sched._logger = logging
sched.start()
logging.info("Starting scheduler...")


@sched.scheduled_job('interval', minutes=30)
def zoho_token_updater():
    try:
        logging.info("Scheduler.zoho_token_updater is running every 30 minutes")
        # sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # sock.bind(("127.0.0.1", 47200))
        TokenHandler().token_controller()
    # except socket.error:
    #     logging.info(f"Scheduler.zoho_token_updater already started, PID {os.getpid()} DO NOTHING")
    except (KeyboardInterrupt, SystemExit):
        logging.info("Stopping scheduler...")
        sched.shutdown()
        logging.info("Scheduler shut down successfully!")
#
#
# @sched.scheduled_job('interval', hours=12)
# def blacklist_updater():
#     try:
#         logging.info("Scheduler.blacklist is running every 12 hourse")
#         sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
#         sock.bind(("127.0.0.1", 47200))
#         push_email_blacklist_to_redis()
#     except socket.error:
#         logging.info(f"Scheduler already started, PID {os.getpid()} DO NOTHING")
#     except (KeyboardInterrupt, SystemExit):
#         logging.info("Stopping scheduler...")
#         sched.shutdown()
#         logging.info("Scheduler shut down successfully!")
#         logging.info("Scheduler shut down successfully!")
