import random
import uuid
from time import time, sleep
from functools import wraps
from multiprocessing import Process
from threading import Lock
from django.core.mail import EmailMultiAlternatives
from django.urls import resolve
import logging
from concurrent.futures import ThreadPoolExecutor
from threading import Semaphore
import os
import pickle
from django.db import close_old_connections
from .queue_size import get_max_workers, get_max_pending, ESTIMATED_WAIT_RATIO

MAX_WORKERS = get_max_workers()
# Total permitted background tasks (running + queued)
MAX_PENDING = get_max_pending()
_executor = ThreadPoolExecutor(max_workers=MAX_WORKERS)
_semaphore = Semaphore(MAX_PENDING)
# track number of actively running tasks
_active_count = 0
_active_lock = Lock()
logger = logging.getLogger(__name__)


def _thread_wrapper(func, args, kwargs, submit_ts):
    # track active running tasks
    global _active_count
    with _active_lock:
        _active_count += 1
    start_ts = time()
    wait_time = start_ts - submit_ts
    try:
        close_old_connections()
        logger.info(f'Function {func.__name__} is called in a separated thread')
        func(*args, **kwargs)
    except Exception:
        logger.exception("Background task failed")
    finally:
        close_old_connections()
        # task finished, decrement active count
        with _active_lock:
            _active_count -= 1
        end_ts = time()
        run_time = end_ts - start_ts
        ratio = wait_time / run_time if run_time > 0 else float('inf')
        logger.info(f"[BG] task {func.__name__} wait={wait_time:.2f}s run={run_time:.2f}s ratio={ratio:.2f}")


def how_long(func):
    """
    Decorator to print a function's execution time
    Time taken for the most recent call to the decorated function can be accessed via the `last_run` attribute
    :param func: function to measure execute time
    :return: last executed time of function
    """
    @wraps(func)
    def timed_func(*args, **kwargs):
        start_time = time()
        result = func(*args, **kwargs)
        stop_time = time()
        timed_func.last_run = stop_time - start_time
        print(f'Calling {func.__name__} took {timed_func.last_run}')
        return result

    return timed_func


def send_email(subject, content, from_email, to_emails=(), html=None, exception=False, attachment=None):
    try:
        if not to_emails:
            to_emails = ('hung.vu@elsanow.io',)
        msg = EmailMultiAlternatives(subject, content, from_email, to_emails)
        if html:
            msg.attach_alternative(html, "text/html")
        if attachment:
            msg.attach(attachment['file_name'], attachment['file_content'], attachment['file_type'])
        msg.send()
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.exception(f'send_email ({subject}, {content}, {from_email}, {to_emails})')
        if exception:
            raise e
        pass


def create_exception_log_decorator(logger=logging, pre_message='', pos_message=''):
    """
    Passing a logger to create a decorator using that logger to log exception of decorated function
    :param logger: a logging instance
    :param pre_message: a message to be log before logging exception
    :param pos_message: a message to be log after logging exception
    :return: decorator function
    """
    def log_decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as ex:
                if pre_message:
                    logger.error('-' * len(pre_message))
                    logger.error(pre_message)
                    logger.error('-' * len(pre_message))
                logger.exception('Calling {} with args={}, kwargs={}'.format(func.__name__, args, kwargs))
                if pos_message:
                    logger.warning('-' * len(pos_message))
                    logger.warning(pos_message)
                    logger.warning('-' * len(pos_message))
                raise ex
        return wrapper
    return log_decorator


class CustomException(Exception):
    pass


def create_exception_email_notify_decorator(mail_subject='', mail_content='', from_email='', to_emails=()):
    """
    create a decorator using that catch exception of decorated function
    :param mail_notify: Send email notify exception
    :param mail_subject: email notification subject
    :param mail_content: email notification content
    :param from_email: email send notification
    :param to_emails: emails to send notification to
    :return: decorator function
    """
    def catch_decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                return result
            except Exception as ex:
                mail_subject_ = 'Exception Notification'
                mail_content_ = f'''
                Error on calling {func.__name__} with args={args}, kwargs={kwargs}.
                Check log for more information.
                '''
                send_email(mail_subject or mail_subject_, mail_content or mail_content_, from_email, to_emails)
                raise ex
        return wrapper
    return catch_decorator


def create_exception_catch_decorator(exception_cls=Exception, custom_exception=None, exception_return=None):
    """
    create a decorator using that catch exception of decorated function
    :param exception_cls: Exception to catch
    :param custom_exception: Exception to raise
    :param exception_return: Value to return if exception
    :return: decorator function
    """
    def catch_decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                result = func(*args, **kwargs)
                return result
            except exception_cls:
                if custom_exception:
                    raise custom_exception
                return exception_return
        return wrapper
    return catch_decorator


exception_catch = create_exception_catch_decorator()


def create_run_async_decorator(thread_or_process='thread', fallback_mode='reject'):
    def run_async(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if thread_or_process != 'thread':
                print(f'Function {func.__name__} is called in a separated process')
                proc = Process(target=func, args=args, kwargs=kwargs)
                proc.start()
                return proc
            # thread-based async with pool and semaphore
            if not _semaphore.acquire(blocking=False):
                msg = f"[BG] too many background tasks (>{MAX_PENDING}), mode={fallback_mode} for {func.__name__}"
                if fallback_mode == 'sync':
                    logger.warning(msg)
                    # execute synchronously in request thread
                    try:
                        return func(*args, **kwargs)
                    except Exception:
                        logger.exception(f"[BG] sync execution failed for {func.__name__}")
                    return None
                # reject mode: drop and return None
                logger.error(msg)
                return None
            # measure task size, skip if unserializable
            try:
                raw = pickle.dumps((func.__qualname__, args, kwargs))
                task_size = len(raw)
            except Exception as e:
                logger.warning(f"[BG] could not pickle args for {func.__name__}: {e}")
                task_size = None
            queued = _executor._work_queue.qsize()
            # log submission with optional size
            info_msg = f"[BG] submit {func.__name__} queued={queued} active={_active_count}/{_executor._max_workers}"
            if task_size is not None:
                info_msg += f" size={task_size}B"
            logger.info(info_msg)
            from time import time as _time
            submit_ts = _time()
            future = _executor.submit(_thread_wrapper, func, args, kwargs, submit_ts)
            def _callback(_f):
                _semaphore.release()
                q = _executor._work_queue.qsize()
                a = len(_executor._threads)
                logger.info(f"[BG] complete {func.__name__} queued={q} active={a}/{_executor._max_workers}")
            future.add_done_callback(_callback)
            return future
        return wrapper
    return run_async


run_async_in_thread = create_run_async_decorator(thread_or_process='thread', fallback_mode='sync')  # for web request
run_async_in_thread_reject_mode = create_run_async_decorator(thread_or_process='thread', fallback_mode='reject')  # for non‑critical cron job (or web request if we have a custom‐metrics HPA (or KEDA) based on CPU queue size)
run_async_in_process = create_run_async_decorator(thread_or_process='process')


@run_async_in_thread
def send_email_async(*args, **kwargs):
    return send_email(*args, **kwargs)


def create_exception_log_decorator_for_class(logger=logging, pre_message='', pos_message='', group='all',
                                             mail_subject='', mail_content='', from_email='', to_emails=()):
    def log_all_class_methods(cls):
        class WrapperClass(cls):
            def __getattribute__(self, s):
                """
                This is called whenever any attribute of a WrapperClass object is accessed.
                """
                x = super(WrapperClass, self).__getattribute__(s)
                groups = group.split(' ')
                if (group != 'all' and s not in groups) or not callable(x):
                    return x
                else:
                    _pre_message = f'{pre_message} \n Where: {cls.__name__}.{s}'
                    d1 = create_exception_log_decorator(logger=logger, pre_message=_pre_message, pos_message=pos_message)
                    if from_email and to_emails:
                        d2 = create_exception_email_notify_decorator(mail_subject=mail_subject, mail_content=mail_content,
                                                                     from_email=from_email, to_emails=to_emails)
                        return d2(d1(x))
                    else:
                        return d1(x)
        return WrapperClass
    return log_all_class_methods


def instance(cls):
    return cls()


def create_log_cookie_decorator_for_class(logger=logging, pre_message='', pos_message=''):
    def log_cookie(cls):
        class WrapperClass(cls):
            max_age = 60 * 60 * 24 * 30  # one month

            def set_cookie(self, request, response):
                visits, browser_id = self.get_cookie(request)

                logger.info('-' * len(pre_message))
                logger.info(pre_message)
                logger.info('-' * len(pre_message))
                current_url = resolve(request.path_info).url_name
                logger.info(f'COOKIE :::: URL: {current_url}, \nbrowser_id: {browser_id}, visits time: {visits}, \n'
                            f'GET params: {dict(request.GET)}, \nPOST params: {dict(request.POST)}')
                logger.info('-' * len(pos_message))
                logger.info(pos_message)
                logger.info('-' * len(pos_message))

                response.set_cookie('visits', visits + 1, max_age=self.max_age)
                response.set_cookie('browser_id', browser_id, max_age=self.max_age)
                return response

            def get_cookie(self, request):
                if request.COOKIES.get('browser_id'):
                    browser_id = request.COOKIES.get('browser_id')
                else:
                    browser_id = str(uuid.uuid4())
                if request.COOKIES.get('visits'):
                    visits = int(request.COOKIES.get('visits'))
                    return visits, browser_id
                return 0, browser_id

            def get(self, request):
                response = super(WrapperClass, self).get(request)
                response = self.set_cookie(request, response)
                return response

            def post(self, request):
                response = super(WrapperClass, self).post(request)
                response = self.set_cookie(request, response)
                return response

        return WrapperClass
    return log_cookie


def create_cache_decorator_for_get_view(cache_func=None, ttl=None):
    def cache_deco(cls):
        class WrapperClass(cls):
            def get(self, request, *args, **kwargs):
                cache = cache_func(request)
                if cache:
                    return cache
                else:
                    response = super(WrapperClass, self).get(request, *args, **kwargs)
                    return cache_func(request, response, ttl)

            def post(self, request, *args):
                response = super(WrapperClass, self).post(request, *args)
                return response

        return WrapperClass
    return cache_deco


def create_retry_decorator(condition_func, waiting_time=1, raise_ex=False, last_exception_handler=None):
    def rerun(func):
        """
        Rerun func if condition is met
        """

        @wraps(func)
        def wrapper(*args, running_time=0, **kwargs):
            running_time += 1
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if condition_func(e, running_time):
                    sleep(waiting_time)
                    return wrapper(*args, running_time=running_time, **kwargs)
                else:
                    if last_exception_handler:
                        return last_exception_handler(func.__name__, str(e), *args, **kwargs)
                    if raise_ex:
                        raise e
        return wrapper
    return rerun


def create_retry_decorator_v2(condition_func, waiting_time=1, raise_ex=False, last_exception_handler=None,
                              pre_run_func=None):
    def rerun(func):
        """
        Rerun func if condition is met
        """

        @wraps(func)
        def wrapper(*args, running_time=0, **kwargs):
            running_time += 1
            try:
                if pre_run_func:
                    pre_run_func()
                return func(*args, **kwargs)
            except Exception as e:
                if condition_func(e, running_time):
                    sleep(waiting_time)
                    return wrapper(*args, running_time=running_time, **kwargs)
                else:
                    if last_exception_handler:
                        return last_exception_handler(func.__name__, str(e), *args, **kwargs)
                    if raise_ex:
                        raise e
        return wrapper
    return rerun


def logger_args(func):
    @wraps(func)
    def wrapper(*arg, **kwargs):
        logging.info("[ZOHO WRAPPER]::: {}({})".format(func.__qualname__, ','.join([str(arg), str(kwargs)])))
        return func(*arg, **kwargs)
    return wrapper


def create_validation_decorator_for_class(validator, fail_case_response=None):
    """
    :param validator: function to validate input and return response in fail cases
    :param fail_case_response: optional - overwrite the validator response
    :return:
    """
    def validate(cls):
        class WrapperClass(cls):
            def get(self, request):
                _fail_case_response = validator(super(WrapperClass, self), request)
                if not _fail_case_response:
                    response = super(WrapperClass, self).get(request)
                    return response
                else:
                    return fail_case_response or _fail_case_response

            def post(self, request):
                _fail_case_response = validator(super(WrapperClass, self), request)
                if not _fail_case_response:
                    response = super(WrapperClass, self).post(request)
                    return response
                else:
                    return fail_case_response or _fail_case_response
        return WrapperClass
    return validate


if __name__ == '__main__':
    def test_async():
        from time import sleep
        run_async = run_async_in_process
        @run_async
        def print_somedata():
            print('starting print_somedata')
            sleep(2)
            print('print_somedata: 2 sec passed')
            sleep(2)
            print('print_somedata: 2 sec passed')
            sleep(2)
            print('finished print_somedata')

        def main():
            print_somedata()
            print('back in main')
            print_somedata()
            print('back in main')
            print_somedata()
            print('back in main')

        main()

    def test_exception_catch():

        @create_exception_catch_decorator(ValueError, CustomException)
        # @create_exception_catch_decorator(ValueError, exception_return='It is me')
        # @exception_catch
        def raise_error():
            raise ValueError

        print(raise_error())

    def test_exception_log():
        @run_async_in_thread
        @exception_catch
        @create_exception_log_decorator(pre_message='It is me!', pos_message='Cheer!')
        # @create_exception_log_decorator(pre_message='It is me!')
        def raise_error():
            raise ValueError

        print(raise_error())

    # @create_exception_log_decorator_for_class(logger=logging, pre_message='Hi', pos_message='Bye', group='all')
    class Test:

        def __init__(self, x):
            self.var = x

        def raise_error(self, x):
            raise ValueError(x)

        def raise_another_error(self, x):
            pass  # prototype only


    @create_exception_log_decorator_for_class(logger=logging, pre_message='Hi', pos_message='Bye', group='get post')
    class ChildTest(Test):
        def raise_another_error(self, x):
            raise ValueError(x)

        def get(self):
            raise ValueError(self.var)

    def test_re_try():
        def cond(e, times):
            if times >= 5:
                return False
            if not isinstance(e, ValueError):
                return False
            return True

        @create_retry_decorator(cond)
        def my_func(x):
            y = random.random()
            print(x, y)

            if x > y:
                raise ValueError('Unexpected')

        my_func(0.8)
    # test_async()
    # test_exception_catch()
    # test_exception_log()
    # Test().raise_error('test')
    # ChildTest().raise_error('child test')
    # ChildTest().raise_another_error('child test')
    # ChildTest('he he').get()
    test_re_try()
