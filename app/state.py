import time

counters = {
    "/healthz": 0,
    "/readyz": 0,
    "/metrics": 0,
}

start_time = time.time()


def is_ready(warmup_seconds):
    return (time.time() - start_time) >= warmup_seconds
