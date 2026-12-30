"""Reconstruct paired privacy decisions from pinned test records and detector outputs."""

import json
from itertools import zip_longest

from .suite import DATA, digest

DETECTORS = ("nvidia-gliner-pii", "presidio-spacy-sm", "scnsoft-pii-encoder-engine-shipped")
HEADS = (
    ("direct_identifier", "indirect_identifier"),
    ("sensitive_attribute", "confidential_content"),
)


def _rows(path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def _wiqaia(root):
    for row in _rows(root / "wiqaia-test.jsonl"):
        text = row["text"]
        if row["split"] != "test" or any(
            text[s["start"] : s["end"]] != s["text"] for s in row["spans"]
        ):
            raise ValueError("Unexpected Wiqaia split or span")
        labels = {span["label"] for span in row["spans"]}
        yield (
            json.dumps({"message": text}, ensure_ascii=False),
            ["".join(str(int(label in labels)) for label in head) for head in HEADS],
        )


def _chars(spans):
    return {i for start, end, *_ in spans for i in range(start, end)}


def _masked(text, hidden):
    parts = []
    for index, char in enumerate(text):
        if (index in hidden) != (index - 1 in hidden):
            parts.append("<mask>" if index in hidden else "</mask>")
        parts.append(char)
    if len(text) - 1 in hidden:
        parts.append("</mask>")
    return "".join(parts)


def _proposals(text, required, optional, masks):
    costs = {
        key: (len(required - hidden), len(hidden - required - optional))
        for key, hidden in masks.items()
    }
    best = min(costs.values())
    answers = [
        "".join(k for k, v in costs.items() if v == target) or "none" for target in (best, (0, 0))
    ]
    return {k: _masked(text, hidden) for k, hidden in masks.items()}, answers


def _pii(root):
    outputs = [_rows(root / f"results_{name}_preds.jsonl") for name in DETECTORS]
    for index, (row, *predictions) in enumerate(
        zip_longest(_rows(root / "data_rows.jsonl"), *outputs)
    ):
        if row is None or None in predictions:
            raise ValueError("Mismatched PII Bench files")
        if row["set"] not in {"gretel", "meddocan", "nemotron", "factrueval"}:
            continue
        text = row["text"]
        spans = row["formless"], row["excluded"]
        protected, optional = [sorted({text[a:b] for a, b, *_ in group}) for group in spans]
        # The detector order depends only on source row and detector name.
        order = sorted(range(3), key=lambda j: digest([index, DETECTORS[j]]))
        masks = {k: _chars(predictions[j]) for k, j in zip("ABC", order)}
        proposals, answers = _proposals(text, *map(_chars, spans), masks)
        state = {"protected": protected, "optional": optional, "proposals": proposals}
        yield json.dumps(state, ensure_ascii=False, separators=(",", ":")), answers


def candidates(name, root, units, images):
    bank = json.loads((DATA / "privacy-questions.json").read_bytes())[name]
    render = {"PII Bench v1": _pii, "Wiqaia PolicyBench": _wiqaia}[name]
    for state, answers in render(root):
        for question, answer in zip(bank, answers, strict=True):
            yield {"state": state, "questions": question}, [answer]
