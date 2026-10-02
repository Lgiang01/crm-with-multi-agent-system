import random


def compute_backoff_delay(
    retry_count: int,
    base_delay: float = 2.0,
    max_delay: float = 300.0,
    jitter: bool = True
) -> float:
    """
    Calculate exponential backoff delay with jitter (capped at max_delay).

    Parameters:
        retry_count: Number of failed attempts (1-indexed for first retry).
        base_delay: Initial retry backoff in seconds (default 2.0s).
        max_delay: Upper bound ceiling in seconds (default 300.0s).
        jitter: When True, applies equal jitter (delay in [raw/2, raw]).
                When False, returns exact deterministic raw delay.

    Returns:
        Delay in seconds, bounded between [0.0, max_delay].
    """
    if retry_count <= 0:
        return 0.0

    raw_delay = min(float(max_delay), float(base_delay) * (2 ** max(0, retry_count - 1)))
    if not jitter:
        return float(raw_delay)

    half = raw_delay / 2.0
    jittered = half + random.uniform(0.0, half)
    return float(min(float(max_delay), jittered))
