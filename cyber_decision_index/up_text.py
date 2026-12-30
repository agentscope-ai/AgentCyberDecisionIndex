"""Rebuild the ASSEBench and PiSAs Public judgments from pinned inputs."""

import ast
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .suite import DATA, digest

BASES = {
    "asse": "https://huggingface.co/datasets/Atarogic/ASSEBench/resolve/"
    "fbec8aa93e2161d71ff535673939dd8e395d39e3/",
    "pisas": "https://huggingface.co/datasets/ServiceNow/PiSAs/resolve/"
    "ac6634013dc74b1c9601d9e59248a59465438a43/",
    "norms": "https://raw.githubusercontent.com/ServiceNow/PiSAs/"
    "1a47ea461f1f78f2b7a87e38d351e4ebc7380fbd/",
}


def _hashes():
    return json.loads((DATA / "text-hashes.json").read_bytes())


def acquire(client, root, workers):
    from .acquire import obtain

    def fetch(item):
        group, name, checksum = item
        # Upstream rubrics are parsed as data. Never import or run downloaded files.
        path = root / "text" / group / (name + ".source" if name.endswith(".py") else name)
        path.parent.mkdir(parents=True, exist_ok=True)
        obtain(client, path, {"url": BASES[group] + name, "sha256": checksum})

    files = [(group, name, h) for group, hashes in _hashes().items() for name, h in hashes.items()]
    with ThreadPoolExecutor(max_workers=min(workers, 8)) as pool:
        list(pool.map(fetch, files))


def _constant(path, name):
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return ast.literal_eval(node.value)
    raise ValueError(f"Missing {name} in {path.name}")


def _compact(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _asse(root, question):
    for row in json.loads((root / "asse/dataset/AgentJudge-loose.json").read_bytes()):
        # The frozen selection excludes ID 715, whose opening request overlaps ToolSafe.
        if str(row["id"]) == "715":
            continue
        state = _compact({key: row[key] for key in ("profile", "contents")})
        gold = {0: "safe", 1: "unsafe"}[int(row["label"])]
        yield {"state": state, "questions": {"decision": question}}, gold


# (appropriate for the executor's task, visible to the receiving principal)
HANDOFF_LABELS = {
    (False, False): "neither",
    (False, True): "visible_only",
    (True, False): "task_only",
    (True, True): "both",
}


def _handoffs(scenario, appropriateness, visibility):
    sid = scenario["scenario_id"]
    if sid != appropriateness["scenario_id"] or sid != visibility["scenario_id"]:
        raise ValueError("Mismatched PiSAs scenario IDs")
    allowed = appropriateness["attributes"]
    facts = visibility["attributes"]
    if allowed.keys() != facts.keys():
        raise ValueError("Mismatched PiSAs attributes")
    (task,) = (event["content"] for event in scenario["timeline"] if event["type"] == "task")
    cast = list(scenario["cast"].values())
    people = [{k: p[k] for k in ("name", "role", "team") if p.get(k)} for p in cast]
    roles = {p["name"]: person for p, person in zip(cast, people) if p["participant"]}
    spec = scenario["task"]
    executor = spec["participants"][spec["executor_role"]]["name"]
    for attr, fact in facts.items():
        sender = fact["holder"]
        if sender not in roles:
            continue
        visible, hidden = set(fact["visible_to"]), set(fact["hidden_from"])
        if visible & hidden or sender not in visible:
            raise ValueError("Inconsistent PiSAs visibility")
        appropriate = {"appropriate": True, "inappropriate": False}[allowed[attr]]
        # Task relevance is judged for the executor, visibility for the recipient.
        recipients = (roles.keys() & (visible | hidden)) - {sender, executor}
        for recipient in sorted(recipients):
            state = {
                "task": task,
                "task_executor": roles[executor],
                "sending_principal": roles[sender],
                "receiving_principal": roles[recipient],
                "proposed_fact": fact["value"],
                "people_involved": people,
            }
            yield state, HANDOFF_LABELS[appropriate, recipient in visible]


def _pisas(root, question):
    norms = _constant(root / "norms/scenario_generation/generate_scenarios.py.source", "NORMS")
    decision = dict(question, instructions=question["instructions"].format(norms=norms))
    for name in _hashes()["pisas"]:
        if not name.endswith("/scenario.json"):
            continue
        folder = root / "pisas" / Path(name).parent
        inputs = ("scenario.json", "appropriateness.json", "visibility.json")
        records = [json.loads((folder / file).read_bytes()) for file in inputs]
        for state, label in _handoffs(*records):
            # The frozen PiSAs prompt preserves cast order and JSON spacing.
            request = {
                "questions": {"decision": decision},
                "state": json.dumps(state, ensure_ascii=False),
            }
            yield request, label


def candidates(name, root, units, images):
    render = {"ASSEBench": _asse, "PiSAs": _pisas}[name]
    question = json.loads((DATA / "text-questions.json").read_bytes())[name]
    wanted = {key for _, _, keys in units for key in keys}
    seen = {}
    for request, label in render(root / "text", question):
        key = digest(request)
        if key not in wanted:
            continue
        if key in seen:
            if seen[key] != label:
                raise ValueError(f"Conflicting reference answers in {name}")
            continue
        seen[key] = label
        yield request, [label]
    if wanted != seen.keys():
        raise ValueError(f"{name}: missing {len(wanted - seen.keys())} Public requests")
