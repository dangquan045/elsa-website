import os
try:
    import psutil
except ImportError:
    psutil = None


_env = os.getenv
ESTIMATED_WAIT_RATIO = 0.8 / 0.2  # ratio of I/O wait to compute time (wait_time / compute_time) (to be monitored)
ratio_env = _env('BACKGROUND_WAIT_RATIO')
if ratio_env:
    ESTIMATED_WAIT_RATIO = float(ratio_env)


def get_max_workers() -> int:
    """
    Compute the ideal number of worker threads based on CPU count and I/O wait ratio,
    allowing override via Django setting BACKGROUND_THREAD_POOL_SIZE.
    """
    cpu = os.cpu_count() or 1
    computed = int(cpu * (1 + ESTIMATED_WAIT_RATIO))
    # Allow override via environment variable
    return int(_env('BACKGROUND_THREAD_POOL_SIZE', str(computed)))


def get_max_pending() -> int:
    """
    Compute the total allowed background tasks (queued + running).
    Uses BACKGROUND_MAX_PENDING_TASKS setting if present,
    """
    # Estimate based on memory budget: use env override or 5% of available memory
    avg_size = int(_env('BACKGROUND_AVG_TASK_SIZE_BYTES', '500'))  # bytes per task (tobe monitored)
    mem_env = _env('BACKGROUND_MAX_QUEUE_MEMORY_MB')
    if mem_env:
        mem_budget_mb = int(mem_env)
    elif psutil:
        avail_bytes = psutil.virtual_memory().available
        mem_budget_mb = int(avail_bytes * 0.05 / (1024 * 1024))
    else:
        mem_budget_mb = int(_env('BACKGROUND_MAX_QUEUE_MEMORY_MB', '200'))
    mem_limit = (mem_budget_mb * 1024 * 1024) // avg_size
    # Estimate based on acceptable wait time
    # throughput = int(_env('BACKGROUND_TASKS_PER_SECOND', '10'))
    # wait_seconds = int(_env('BACKGROUND_MAX_WAIT_SECONDS', '10'))
    # wait_limit = throughput * wait_seconds
    # # # choose the stricter limit
    # default_pending = min(mem_limit, wait_limit)
    # Manual override via environment variable
    return int(_env('BACKGROUND_MAX_PENDING_TASKS', mem_limit))
