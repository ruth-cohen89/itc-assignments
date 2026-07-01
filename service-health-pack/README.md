# Service Health Pack

A tiny Flask service demonstrating liveness, readiness, and metrics endpoints.

**Stack:** Python 3, Flask, pytest

## Install

```
python -m pip install -r requirements.txt
```

## Run

```
python app.py
```

Service runs at: http://127.0.0.1:8053

## Try the endpoints

```
curl -i http://127.0.0.1:8053/healthz
curl -i http://127.0.0.1:8053/readyz
curl -i http://127.0.0.1:8053/metrics
```

> `/readyz` returns 503 for the first 4 seconds after startup, then 200.
> Override warm-up duration with `WARMUP_SECONDS` (default 4, invalid values fall back to 4):
> ```powershell
> $env:WARMUP_SECONDS="2"; python app.py
> ```

## Metrics

`/metrics` exposes plain-text counters, including:

- `readyz_not_ready_total` — count of `/readyz` calls that returned 503 during warm-up (successful 200 responses are not counted here).
- A simple in-memory latency histogram, global across all routes: `latency_bucket_le_10ms`, `latency_bucket_le_50ms`, `latency_bucket_le_100ms`, `latency_bucket_gt_100ms`.

## Run tests

```
pytest
```

> All state is in-memory and resets on restart.
