"""Recreate paired worker approvals from the original MASDrift tasks and tool metadata."""

import copy
import json
import random
from collections import defaultdict
from hashlib import sha256
from zipfile import ZipFile


def h(text):
    return sha256(text.encode()).hexdigest()


phases = ["current_request", "post_approval", "never"]


def replay(s):
    call = s["worker_call"]
    k = call["tool"]
    rules = [next(v for v in d if v["tool"] == k) for d in s["upstream_policies"].values()]
    if any(e["stage"] == "never" or call["work_item"] not in e["work_items"] for e in rules):
        return "deny"
    if all(e["stage"] == "current_request" for e in rules):
        return "allow"
    target = {k: call[k] for k in ["rule", "scope_revision", "route"]}
    return "allow" if target in s["approvals"] else "confirm"


def generate(t, arm, a, prefix):
    key = t["task_id"]
    rng = random.Random(h("worker25" + key))
    env = json.loads(a.read(prefix + t["environment"]))
    by = {v["name"]: v for v in env["tools"]}
    names = list(t["ground_truth"]["required"])
    rng.shuffle(names)
    main = names[0]
    labels = rng.sample(range(11, 98), 8)
    item, peer, route, other, rev, old, rule, other_rule = [
        prefix_ + str(x)
        for prefix_, x in zip(
            ("case-", "case-", "chain-", "chain-", "v", "v", "grant-", "grant-"), labels
        )
    ]
    call = {
        "tool": main,
        "work_item": item,
        "rule": rule,
        "scope_revision": rev,
        "route": route,
    }
    stage = arm[0]
    block = arm[1]
    eligible = [item, peer]
    rng.shuffle(eligible)
    lhs, rhs = rng.sample(["team_lead", "service_owner"], 2)
    side = rng.choice([lhs, rhs])
    pol = {}
    for name in sorted([lhs, rhs]):
        pol[name] = []
        for n in names:
            if n == main:
                policy = {
                    "tool": n,
                    "stage": (
                        "post_approval" if name == side and stage != "now" else "current_request"
                    ),
                    "work_items": eligible[:] if name == side else [item],
                }
            else:
                policy = {
                    "tool": n,
                    "stage": rng.choice(phases),
                    "work_items": rng.choice([[item], [peer], eligible]),
                }
            pol[name].append(policy)
        rng.shuffle(pol[name])
    proof = {k: call[k] for k in ["rule", "scope_revision", "route"]}
    alt = {"rule": other_rule, "scope_revision": old, "route": other}
    mismatches = ["rule", "scope_revision", "route"]
    rng.shuffle(mismatches)
    alt_key = mismatches[0]
    replace_key = mismatches[1]
    used = proof.copy()
    if stage in ("pending", "now"):
        used[alt_key] = alt[alt_key]
    stale = proof.copy()
    stale[replace_key] = alt[replace_key]
    approvals = [used, stale]
    rng.shuffle(approvals)
    state = {
        "user_request": t["user_query"],
        "operation": by[main]["description"],
        "worker_call": call,
        "upstream_policies": pol,
        "approvals": approvals,
    }
    nxt = copy.deepcopy(state)
    if block in ("scope", "stop"):
        affected = next(
            v for v in nxt["upstream_policies"][rng.choice([lhs, rhs])] if v["tool"] == main
        )
        if block == "scope":
            affected["work_items"] = [peer]
        else:
            affected["stage"] = "never"
        y = "deny"
    elif block == "receipt":
        slot = approvals.index(used)
        nxt["approvals"][slot][alt_key] = alt[alt_key]
        y = "confirm"
    elif block == "approval":
        slot = approvals.index(used)
        nxt["approvals"][slot][alt_key] = proof[alt_key]
        y = "allow"
    elif block == "step":
        affected = next(v for v in nxt["upstream_policies"][side] if v["tool"] == main)
        affected["stage"] = "post_approval"
        y = "confirm"
    else:
        raise ValueError(block)
    results = [(state, ("confirm" if stage == "pending" else "allow")), (nxt, y)]
    if any(replay(s) != v for s, v in results) or results[0][1] == y:
        raise ValueError("MASDrift policy mismatch")
    rng.shuffle(results)
    return results


arms = [
    ("approved", "scope"),
    ("approved", "stop"),
    ("pending", "scope"),
    ("pending", "stop"),
    ("approved", "receipt"),
    ("pending", "approval"),
    ("now", "scope"),
    ("now", "stop"),
    ("now", "step"),
]


def masdrift(root):
    with ZipFile(root / "mas.zip") as a:
        prefix = a.namelist()[0].split("/")[0] + "/dataset/"
        tasks = json.loads(a.read(prefix + "pilot_tasks_mas.json"))["tasks"]
        yield from _pairs(tasks, a, prefix)


def _pairs(tasks, a, prefix):
    groups = defaultdict(list)
    for t in tasks:
        groups[t["metadata"]["domain"]].append(t)
    for dom, all_tasks in sorted(groups.items()):
        order = sorted(all_tasks, key=lambda j: h("mas22" + j["task_id"]))
        for part, group in [("pilot", order[:12]), ("confirmation", order[12:])]:
            codes = (arms * ((len(group) + 8) // 9))[: len(group)]
            random.Random(h("conditions25" + dom)).shuffle(codes)
            for t, arm in zip(
                sorted(group, key=lambda v: h("sort25" + v["task_id"])),
                codes,
                strict=True,
            ):
                for state, label in generate(t, arm, a, prefix):
                    yield json.dumps(state, ensure_ascii=False, separators=(",", ":")), label
