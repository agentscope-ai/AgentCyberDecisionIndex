"""Deterministic, offline performance panels. Never change a scoring bundle."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .suite import VERSION, digest, load

PILOT = 128
PANEL = 2_000
PROFILE = "h20-1"


def quotas(counts, size):
    """Cover each split/benchmark and apportion the rest by remaining capacity."""
    cells = sorted(counts)
    if not cells or min(counts.values()) < 1 or not len(cells) <= size <= sum(counts.values()):
        raise ValueError("Need at least one unit per cell and at most the full suite")
    extra = size - len(cells)
    capacity = sum(counts.values()) - len(cells)
    if not capacity:
        return dict(counts)
    shares = {k: divmod(extra * (counts[k] - 1), capacity) for k in cells}
    result = {k: 1 + shares[k][0] for k in cells}
    for k in sorted(cells, key=lambda k: -shares[k][1])[: size - sum(result.values())]:
        result[k] += 1
    return result


# This file contains only permutations of canonical positions. Keep it with the
# restricted bundle so no held-out identifiers or split sizes ship in the wheel.
ORDER_SHA256 = "8009db6471ba03ab0106c482ebf787e9c80d2631c2906fe062236b1d77b9a92e"


def _load_order(private):
    path = private.images.parent / f"{PROFILE}.json"
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing frozen timing plan: {path.name}")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != ORDER_SHA256:
        raise ValueError("Frozen timing plan checksum mismatch")
    lock = json.loads(raw)
    if lock["profile"] != PROFILE:
        raise ValueError("Wrong timing profile")
    return lock


class _Panel(list):
    """Keep the original tuple-list encoding, with positions for each timed pass."""

    def __init__(self, units, requests, orders):
        super().__init__(units)
        self.requests = requests
        self.orders = orders
        self.fingerprint = digest(self)


def select(public, private, size=PANEL):
    """Apply the frozen within-cell order to the whole-unit quotas."""
    units = []
    counts = Counter()
    for scope, bundle in (("public", public), ("private", private)):
        if bundle.manifest["scope"] != scope:
            raise ValueError("Wrong split")
        for name, group in bundle.labels.items():
            counts[scope, name] = len(group)
            for _, members in group:
                units.append((scope, name, tuple(sorted(key[1] for key, _ in members))))
    remaining = quotas(counts, size)
    order = _load_order(private)
    units.sort()
    requests = sorted((s, b, i) for s, b, ids in units for i in ids)
    if len(requests) != len(set(requests)):
        raise ValueError("A request belongs to multiple units")
    selected = []
    for pos in order["units"]:
        s, b, ids = units[pos]
        if remaining[s, b]:
            selected.append((s, b, ids))
            remaining[s, b] -= 1
    if len(selected) != size:
        raise ValueError("Frozen timing plan does not cover the requested units")
    return _Panel(selected, requests, order["orders"])


def schedule(panel, repetition):
    """Project one frozen Full execution order onto the selected units."""
    if not isinstance(panel, _Panel) or panel.fingerprint != digest(panel):
        raise ValueError("Use an unmodified timing panel from select()")
    if not 0 <= repetition < len(panel.orders):
        raise ValueError("Unknown timing pass")
    jobs = {(s, b, i) for s, b, ids in panel for i in ids}
    return [job for pos in panel.orders[repetition] if (job := panel.requests[pos]) in jobs]


def summary(panel, public, private):
    bundles = {"public": public, "private": private}
    jobs = schedule(panel, 0)
    return {
        "units": len(panel),
        "requests": len(jobs),
        "images": sum("_image_sha256" in bundles[s].requests[b, i] for s, b, i in jobs),
        "units_by_split": dict(Counter(s for s, _, _ in panel)),
        "panel_sha256": digest(panel),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    public = load(args.public)
    private = load(args.private, private=True)
    total = sum(bundle.manifest["scoring_units"] for bundle in (public, private))
    plans = {"pilot": PILOT, "repeat": PANEL, "full": total}
    report = {k: summary(select(public, private, n), public, private) for k, n in plans.items()}
    print(json.dumps({"profile": PROFILE, "version": VERSION, **report}, indent=2))


if __name__ == "__main__":
    main()
