from flask import Blueprint
from . import state
from .config import WARMUP_SECONDS

bp = Blueprint("health", __name__)


@bp.route("/healthz")
def healthz():
    state.counters["/healthz"] += 1
    return "ok", 200


@bp.route("/readyz")
def readyz():
    state.counters["/readyz"] += 1
    if state.is_ready(WARMUP_SECONDS):
        return "ready", 200
    state.counters["readyz_not_ready"] += 1
    return "not ready yet", 503


@bp.route("/metrics")
def metrics():
    state.counters["/metrics"] += 1
    lines = [
        f"healthz_requests_total {state.counters['/healthz']}",
        f"readyz_requests_total {state.counters['/readyz']}",
        f"metrics_requests_total {state.counters['/metrics']}",
        f"readyz_not_ready_total {state.counters['readyz_not_ready']}",
        f"latency_bucket_le_10ms {state.latency_buckets['le_10ms']}",
        f"latency_bucket_le_50ms {state.latency_buckets['le_50ms']}",
        f"latency_bucket_le_100ms {state.latency_buckets['le_100ms']}",
        f"latency_bucket_gt_100ms {state.latency_buckets['gt_100ms']}",
    ]
    return "\n".join(lines) + "\n", 200, {"Content-Type": "text/plain"}
