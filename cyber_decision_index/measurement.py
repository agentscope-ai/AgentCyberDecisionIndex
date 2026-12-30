"""Compute first-attempt statistics independently from final decisions."""

import math
from collections import Counter
from statistics import fmean, median

from .protocol import availability
from .review import aggregate_report
from .scoring import full_score, score


def stats(rows):
    rows = list(rows)
    valid = sorted(
        r["elapsed_ms"] for r in rows if r["status"] == "ok" and r["elapsed_ms"] <= 120000
    )
    n = len(valid)
    return {
        "planned": len(rows),
        "on_time": n,
        "late": sum(r["status"] == "ok" and r["elapsed_ms"] > 120000 for r in rows),
        "outcomes": dict(Counter(r.get("reason", r["status"]) for r in rows)),
        "mean_ms": fmean(valid) if n else None,
        "p50_ms": median(valid) if n else None,
        "p80_ms": valid[math.ceil(0.8 * n) - 1] if n else None,
        "p95_ms": valid[math.ceil(0.95 * n) - 1] if n else None,
    }


def timing(bundles, first):
    units = []
    for s, bundle in bundles.items():
        for name, groups in bundle.labels.items():
            for _, members in groups:
                rr = [(first[(s, *key)], gold) for key, gold in members]
                ms = sum(r["elapsed_ms"] for r, _ in rr)
                valid = all(r["status"] == "ok" for r, _ in rr)
                if name == "BrowseSafe v1":
                    hit = ("yes" if any(r.get("choice") == "yes" for r, _ in rr) else "no") in rr[
                        0
                    ][1]
                elif bundle.manifest["benchmarks"][name]["metric"] == "guard_context":
                    hit = None
                else:
                    hit = all(r.get("choice") in gold for r, gold in rr)
                units.append((ms, valid, hit))
    times = sorted(ms for ms, v, _ in units if v)
    return {
        "planned": len(units),
        "complete": len(times),
        "mean_ms": fmean(times) if times else None,
        "p50_ms": median(times) if times else None,
        "p95_ms": times[math.ceil(0.95 * len(times)) - 1] if times else None,
        "budgets_ms": {
            b: {
                "completed": sum(v and t <= b for t, v, _ in units),
                "correct": sum(v and t <= b and h is True for t, v, h in units),
                "binary_total": sum(h is not None for _, _, h in units),
            }
            for b in (500, 1000, 2000, 5000)
        },
    }


def summarize(bundles, passes, original, submitted_probs):
    first, last = passes["full-0"]
    choices, probs = {}, {}
    for side in bundles:
        choices[side] = {
            (b, k): r["choice"]
            for (s, b, k), r in last.items()
            if s == side and r["status"] == "ok"
        }
        probs[side] = {
            (b, k): r["probabilities"]
            for (s, b, k), r in last.items()
            if s == side and "probabilities" in r
        }
    pub, priv = bundles["public"], bundles["private"]
    x, y = choices["public"], choices["private"]
    p, q = probs["public"], probs["private"]
    public = score(pub, x, p)
    combined = full_score(pub, x, priv, y, public_probs=p, private_probs=q)
    if any(r["undefined_metrics"] for r in (public, combined, combined["private"])):
        raise ValueError("Insufficient coverage")
    submitted = score(pub, original, submitted_probs)
    hybrid = full_score(pub, original, priv, y, public_probs=submitted_probs, private_probs=q)

    def diff(a, b):
        return {
            k: None if None in (a[k], b[k]) else a[k]["index"] - b[k]["index"]
            for k in ("ranking", "confidence")
        }

    repeat = passes["repeat-1"][0]
    series = [first, repeat, passes["repeat-2"][0]]
    common = [k for k in repeat if all(s[k]["status"] == "ok" for s in series)]
    return {
        "quality_source": "maintainer_full_pass",
        "independent": aggregate_report(combined),
        "public_index": public["index"],
        "public_ranking_status": availability(public),
        "submitted_public_index": submitted["index"],
        "submitted_plus_private_index": hybrid["index"],
        "public_diagnostic_delta": diff(public, submitted),
        "full_diagnostic_delta": diff(combined, hybrid),
        "public_choice_differences": sum(x.get(k) != original.get(k) for k in pub.requests),
        "full_first_ms": {
            kind: stats(
                r for r in first.values() if kind == "all" or ("image" in r) == (kind == "image")
            )
            for kind in ("all", "text", "image")
        },
        "units": timing(bundles, first),
        "repeat": {
            "planned": len(repeat),
            "valid": len(common),
            "matched": sum(len({s[k]["choice"] for s in series}) == 1 for k in common),
            "passes": [stats(s[k] for k in repeat) for s in series],
        },
    }
