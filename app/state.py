import time

counters = {
    "/healthz": 0,
    "/readyz": 0,
    "/metrics": 0,
    "readyz_not_ready": 0,
}

latency_buckets = {
    "le_10ms": 0,
    "le_50ms": 0,
    "le_100ms": 0,
    "gt_100ms": 0,
}

start_time = time.time()


def is_ready(warmup_seconds):
    return (time.time() - start_time) >= warmup_seconds


def record_latency(seconds):
    ms = seconds * 1000
    if ms <= 10:
        latency_buckets["le_10ms"] += 1
    elif ms <= 50:
        latency_buckets["le_50ms"] += 1
    elif ms <= 100:
        latency_buckets["le_100ms"] += 1
    else:
        latency_buckets["gt_100ms"] += 1
