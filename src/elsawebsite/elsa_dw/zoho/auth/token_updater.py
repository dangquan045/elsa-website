#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging

from ..commons.scheduler import sched
from .token_handler import TokenHandler

logging.basicConfig()
logging.getLogger('apscheduler').setLevel(logging.WARNING)


@sched.scheduled_job('interval', minutes=30)
def zoho_token_updater():
    try:
        logging.info("Scheduler.zoho_token_updater is running every 30 minutes")
        TokenHandler().token_controller()
    except (KeyboardInterrupt, SystemExit):
        logging.info("Stopping scheduler...")
        sched.shutdown()
        logging.info("Scheduler shut down successfully!")


