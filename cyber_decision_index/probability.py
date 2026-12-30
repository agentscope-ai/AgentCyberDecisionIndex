"""Probability diagnostics for complete scoring units. No fitted thresholds."""

import math
from collections import defaultdict
from itertools import groupby
from statistics import fmean

from .suite import question


def distribution(values, criteria):
    """Accept rounding at four decimal places, preserving an already normalized vector."""
    if not isinstance(values, dict) or values.keys() != criteria.keys() or not values:
        raise ValueError("Expected one probability per allowed choice")
    if any(type(v) not in (float, int) or not 0 <= v <= 1 for v in values.values()):
        raise ValueError("Probabilities must be finite numbers in [0, 1]")
    total = math.fsum(values.values())
    if abs(total - 1) > 0.000052 * len(values):
        raise ValueError("Probabilities must sum to one")
    if abs(total - 1) <= 1e-14:
        return values
    return {k: v / total for k, v in values.items()}


def validate(suite, choices, probabilities):
    if not probabilities.keys() <= choices.keys():
        raise ValueError("Distribution without a decision")
    normalized = {}
    for key, values in probabilities.items():
        criteria = question(suite.requests[key])[1]["criteria"]
        if choices[key] not in criteria:
            raise ValueError("Unknown selected option")
        normalized[key] = distribution(values, criteria)
    return normalized


def average_precision(events, *, missed_positive=0.0, missed_negative=0.0):
    """Each event is (is_positive, score, weight). Admit a whole tie at once."""
    # A missing negative precedes every returned score. A missing positive
    # contributes no hit at any threshold but remains in the recall denominator.
    total = missed_negative
    positive = area = 0.0
    ordered = sorted(events, key=lambda e: e[1], reverse=True)
    for _, ties in groupby(ordered, key=lambda e: e[1]):
        increment = 0.0
        for hit, _, weight in ties:
            total += weight
            if hit:
                increment += weight
        positive += increment
        area += increment * positive / total
    support = positive + missed_positive
    return area / support if support else None


def fields(name, gold, probs):
    """Map a joint option to binary field events using the pinned option alphabet."""
    if name == "PII Bench v1":
        return [(t in gold, math.fsum(p for x, p in probs.items() if t in x)) for t in "ABC"]
    if all(set(x) <= {"0", "1"} and len(x) == len(gold) for x in probs):
        return [
            (bit == "1", math.fsum(p for x, p in probs.items() if x[i] == "1"))
            for i, bit in enumerate(gold)
        ]
    if "none" in probs and any("+" in x for x in probs):
        return [
            (t in gold.split("+"), math.fsum(p for x, p in probs.items() if t in x.split("+")))
            for t in probs
            if t != "none" and "+" not in t
        ]
    return []


def diagnostics(name, units, choices, probabilities, *, page=False, frozen_requests=None):
    events = defaultdict(list)
    missed = defaultdict(lambda: [0.0, 0.0])
    losses = []
    for _, members in units:
        missing = any(key not in choices for key, _ in members)
        if missing:
            if frozen_requests is None:
                continue
            # Recover event support only. No partial decision or score is used.
            decisions = [
                (gold[0], None, dict.fromkeys(question(frozen_requests[k])[1]["criteria"], 0.0))
                for k, gold in (members[:1] if page else members)
            ]
        else:
            decisions = [(gold[0], choices[k], probabilities[k]) for k, gold in members]
        if page and not missing:
            risk = max(p["yes"] for _, _, p in decisions)
            choice = "yes" if any(z == "yes" for _, z, _ in decisions) else "no"
            decisions = [(decisions[0][0], choice, {"yes": risk, "no": 1 - risk})]
        if not missing:
            losses.append(fmean((p[z] - int(y == z)) ** 2 for y, z, p in decisions))

        def record(label, hit, value, mass, missing=missing):
            if missing:
                missed[label][int(hit)] += mass
            else:
                events[label].append((hit, value, mass))

        for y, _, vector in decisions:
            weight = 1 / len(decisions)
            binary = fields(name, y, vector)
            if binary:
                for hit, p in binary:
                    record(True, hit, p, weight / len(binary))
                    record(False, not hit, 1 - p, weight / len(binary))
            else:
                for label, p in vector.items():
                    record(label, y == label, p, weight)

    n, valid = len(units), len(losses)
    coverage = valid / n
    loss = (math.fsum(losses) + n - valid) / n
    confidence = {"method": "top_choice_brier", "raw": loss, "chance": 0, "index": 100 * (1 - loss)}
    aps = [
        average_precision(events[k], missed_positive=missed[k][1], missed_negative=missed[k][0])
        for k in dict.fromkeys((*events, *missed))
    ]
    if not valid or len(aps) < 2 or None in aps:
        return None, confidence
    raw = fmean(aps) if frozen_requests is not None else coverage * fmean(aps)
    base = 1 / len(aps)
    ranking = {
        "method": "macro_ap",
        "raw": raw,
        "chance": base,
        "index": 100 * max(0, (raw - base) / (1 - base)),
    }
    return ranking, confidence
