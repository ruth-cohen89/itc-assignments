import os

PORT = 8053

_DEFAULT_WARMUP = 4

def _parse_warmup() -> int:
    raw = os.getenv("WARMUP_SECONDS", "")
    try:
        value = int(raw)
        if value < 0:
            raise ValueError
        return value
    except (ValueError, TypeError):
        return _DEFAULT_WARMUP

WARMUP_SECONDS = _parse_warmup()
