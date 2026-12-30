"""Public predictions contain only request and option ordinals in a fixed order."""

import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from . import vision
from .runner import replay
from .scoring import score
from .suite import question


def positions(suite):
    if suite.manifest["scope"] != "public":
        raise ValueError("Only Public predictions can be exported")
    for index, key in enumerate(sorted(suite.requests)):
        yield index, key, sorted(question(suite.requests[key])[1]["criteria"])


def encode(suite, archive, config, result):
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        path = Path(tmp) / "results.jsonl"
        path.write_bytes(z.read(path.name))
        return encode_run(suite, path, config, result)


def encode_run(suite, path, config, result):
    choices, _ = replay(path, suite, result["run_id"], image_policy=vision.policy(config))
    rows = []
    for i, key, options in positions(suite):
        pick = options.index(choices[key]) if key in choices else None
        rows.append(json.dumps({"row": i, "pick": pick}, separators=(",", ":")) + "\n")
    data = "".join(rows).encode("ascii")
    if rescore(suite, data)["index"] != result["index"]:
        raise ValueError("Compact score mismatch")
    return data


def rescore(suite, data):
    choices = {}
    lines = iter(data.splitlines())
    for i, key, options in positions(suite):
        row = json.loads(next(lines, b"{}"))
        if (
            not isinstance(row, dict)
            or set(row) != {"row", "pick"}
            or type(row["row"]) is not int
            or row["row"] != i
        ):
            raise ValueError("Invalid or missing compact row")
        pick = row["pick"]
        if pick is not None:
            if type(pick) is not int or not 0 <= pick < len(options):
                raise ValueError("Invalid option index")
            choices[key] = options[pick]
    if next(lines, None) is not None:
        raise ValueError("Unexpected compact rows")
    return score(suite, choices)


def upload(api, repo, data):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
        raise ValueError("Expected public dataset owner/name")
    info = api.dataset_info(repo)
    if (
        info.id != repo
        or info.private is not False
        or info.gated is not False
        or not re.fullmatch("[0-9a-f]{40}", info.sha or "")
    ):
        raise ValueError("Expected a public ungated dataset with a commit")
    digest = sha256(data).hexdigest()
    filename = f"public-v1.0/{digest}.jsonl"
    revision = api.upload_file(
        repo_id=repo,
        repo_type="dataset",
        path_or_fileobj=data,
        path_in_repo=filename,
        parent_commit=info.sha,
        commit_message="Add Public decision ordinals",
    ).oid
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Missing dataset commit")
    path = api.hf_hub_download(
        repo_id=repo,
        repo_type="dataset",
        filename=filename,
        revision=revision,
        token=False,
        force_download=True,
    )
    if Path(path).read_bytes() != data:
        raise ValueError("Public prediction download mismatch")
    return f"https://huggingface.co/datasets/{repo}/resolve/{revision}/{filename}"
