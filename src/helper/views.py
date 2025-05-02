import os
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from .profile import _executor, MAX_PENDING, _active_count


@require_GET
def bg_queue_status(request):
    return JsonResponse({
        "pid": os.getpid(),
        "queued":   _executor._work_queue.qsize(),
        "active": _active_count,
        "pooling": len(_executor._threads),  # number of threads in the pool
        "max_workers": _executor._max_workers,
        "max_pending": MAX_PENDING,
    })