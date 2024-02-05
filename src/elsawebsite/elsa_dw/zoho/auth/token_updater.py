#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
import socket
import os

from ..commons.scheduler import sched
from .token_handler import TokenHandler

# logging.basicConfig()
logging.getLogger('apscheduler').setLevel(logging.WARNING)


@sched.scheduled_job('interval', minutes=30)
def zoho_token_updater():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 47200))
        logging.info("Scheduler.zoho_token_updater is running every 30 minutes")
        TokenHandler().token_controller()
    except socket.error:
        # To make sure scheduled_job only run in 1 process
        logging.info(f"Scheduler.zoho_token_updater already started, PID {os.getpid()} DO NOTHING")
    except (KeyboardInterrupt, SystemExit):
        logging.info("Stopping scheduler...")
        sched.shutdown()
        logging.info("Scheduler shut down successfully!")


