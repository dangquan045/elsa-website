#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import os
# import socket

from apscheduler.schedulers.background import BackgroundScheduler

from .token_handler import TokenHandler

logger = logging.getLogger(__name__)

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
        'apscheduler.job_defaults.max_instances': '1',
        'apscheduler.timezone': 'UTC',
    }
)

sched._logger = logging
sched.start()
logger.info("Starting scheduler...")


@sched.scheduled_job('interval', minutes=30)
def zoho_token_updater():
    try:
        logger.info("Scheduler is running every 30 minutes")
        # sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # sock.bind(("127.0.0.1", 47200))
        TokenHandler().token_controller()
    # except socket.error:
    #     logger.info(f"Scheduler already started, PID {os.getpid()} DO NOTHING")
    except (KeyboardInterrupt, SystemExit):
        logger.info("Stopping scheduler...")
        sched.shutdown()
        logger.info("Scheduler shut down successfully!")
