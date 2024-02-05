import logging

from apscheduler.schedulers.background import BackgroundScheduler

# logging.basicConfig()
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

    # except socket.error:
    #     logging.info(f"Scheduler already started, PID {os.getpid()} DO NOTHING")


sched._logger = logging
sched.start()
