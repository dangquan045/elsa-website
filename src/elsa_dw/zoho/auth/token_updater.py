#!/usr/bin/env python
# -*- coding: utf-8 -*-
__author__ = "Tomia"
__maintainer__ = "Tomia"
__email__ = "tomia@elsanow.io"

import logging
from apscheduler.schedulers.background import BackgroundScheduler
from .authenticator import OAuthenticator

logging.basicConfig()
logging.getLogger(__name__).setLevel(logging.INFO)


sched = BackgroundScheduler(
            {
                'apscheduler.executors.default': {
                    'class': 'apscheduler.executors.pool:ThreadPoolExecutor',
                    'max_workers': '2'
                },
                'apscheduler.jobstores.memory': {
                    'class': 'apscheduler.jobstores.memory:MemoryJobStore',
                },
                'apscheduler.job_defaults.coalesce': 'false',
                'apscheduler.job_defaults.max_instances': '2',
                'apscheduler.timezone': 'Asia/Ho_Chi_Minh',
            }
        )

sched.start()


@sched.scheduled_job('interval', minutes=54)
def updater():
    try:
        OAuthenticator().token_controller()
    except (KeyboardInterrupt, SystemExit) as e:
        sched.shutdown(wait=False)
        raise e
#
#
# @sched.scheduled_job('interval', minutes=5)
# def health_check():
#     try:
#         _saved_token: dict = TokenPersistence().get_token
#         if _saved_token is None:
#             OAuthenticator().refresh_access_token()
#         elif _saved_token is not None:
#             now: int = pendulum.now(tz="Asia/Ho_Chi_Minh").int_timestamp
#             token_expired_in: int = int((int(_saved_token.get("expired_time")) - now) / 60)
#             if now > token_expired_in
#     except crm_exceptions.TokenPersistenceError:
#         raise crm_exceptions.TokenPersistenceError(
#             "An error occurred while getting the token!!!"
#         )
