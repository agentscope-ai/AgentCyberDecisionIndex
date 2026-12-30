"""Versioned evidence metadata. This module never computes a leaderboard score."""

import json
import platform
import zlib
from hashlib import sha256

from PIL import Image

from .metric_versions import CURRENT_VERSION, PUBLISHED
from .suite import VERSION

TOOLKIT = "0.3.14"
AGGREGATION = {
    "id": "private-40-v1",
    "shared": 0.6,
    "exclusive": 0.4,
    "areas": "equal",
    "public_full": "benchmark_mean",
}


def fingerprint(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    ).hexdigest()


def protocol():
    return {
        "suite_version": VERSION,
        "metric_version": CURRENT_VERSION,
        "scoring_policy": PUBLISHED,
        "aggregation": AGGREGATION,
        "aggregation_sha256": fingerprint(AGGREGATION),
        "toolkit_version": TOOLKIT,
    }


def identity(config):
    # A routing alias and URL are local deployment details. The execution
    # fingerprint below still changes with either, as does the original run ID.
    options = dict(config["options"])
    if config["engine"] == "http":
        for name in ("base_url", "timeout", "served_model_name"):
            options.pop(name, None)
        options.setdefault("image_transport", "image_url")
    options.setdefault("image_policy", "native")
    return fingerprint({**config, "options": options})


def runtime():
    return {
        "python": platform.python_version(),
        "pillow": Image.__version__,
        "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "toolkit": TOOLKIT,
    }


def availability(result):
    if not result["answered"] or result["probability_count"] != result["answered"]:
        return "incomplete_probability_coverage"
    if result["ranking"] is None:
        if result["version"] == VERSION and "MCPTox" in result["benchmarks"]:
            return "MCPTox: 11 options, 10 supported reference classes; macro-AP undefined"
        return "undefined_ap_or_no_complete_units"
    return "available"


def receipt_stats(path):
    from collections import Counter

    counts = Counter()
    first = Counter()
    seen = set()
    retries_ms = 0
    with path.open(encoding="utf-8") as stream:
        for row in map(json.loads, stream):
            k = row["benchmark"], row["id"]
            counts[row["status"]] += 1
            if k not in seen:
                first[row["status"]] += 1
                seen.add(k)
            else:
                retries_ms += row["elapsed_ms"]
    return {
        "first": dict(first),
        "attempts": sum(counts.values()),
        "retries": sum(counts.values()) - len(seen),
        "retry_ms": round(retries_ms, 3),
        "final_ok": counts["ok"],
        "requests": len(seen),
    }
