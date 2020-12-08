#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from .token_handler import TokenHandler

logger = logging.getLogger(__name__)


sched = BackgroundScheduler(
    {
        'apscheduler.executors.default': {
            'class': 'apscheduler.executors.pool:ThreadPoolExecutor',
            'max_workers': '4'
        },
        'apscheduler.jobstores.memory': {
            'class': 'apscheduler.jobstores.memory:MemoryJobStore',
        },
        'apscheduler.job_defaults.coalesce': 'False',
        'apscheduler.job_defaults.max_instances': '1',
        'apscheduler.timezone': 'UTC',
        # 'apscheduler.misfire_grace_time': '120',
    }
)

sched._logger = logging
sched.start()


@sched.scheduled_job('interval', minutes=5)
def zoho_token_updater():
    try:
        logger.info("Starting scheduler...")
        ZOHOAuthenticator().token_controller()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Stopping scheduler...")
        sched.shutdown()
        logger.info("Scheduler shut down successfully!")


