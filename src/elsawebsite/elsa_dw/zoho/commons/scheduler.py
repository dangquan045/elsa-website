import logging
import os
import socket

from apscheduler.schedulers.background import BackgroundScheduler

logging.basicConfig()
logging.getLogger('apscheduler').setLevel(logging.WARNING)


def config_sche():
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 47200))
        return BackgroundScheduler(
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

    except socket.error:
        logging.info(f"Scheduler already started, PID {os.getpid()} DO NOTHING")


sched = config_sche()
sched._logger = logging
sched.start()
