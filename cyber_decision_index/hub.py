"""Transfer only a checked Public archive. Nothing here grants approval."""

import json
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from .profile import validate_profile
from .runner import evaluate
from .submission import FILES, SECRET

MAX_BYTES = 300_000_000


def checked(suite, archive):
    """Recompute from a fresh directory, without trusting the archive's filenames."""
    if archive.stat().st_size > MAX_BYTES:
        raise ValueError("Archive too large")
    with TemporaryDirectory() as tmp, ZipFile(archive) as z:
        if sorted(z.namelist()) != sorted(FILES) or z.comment:
            raise ValueError("Expected only the three evidence files")
        for entry in z.infolist():
            if entry.file_size > MAX_BYTES or (entry.external_attr >> 28) not in (0, 8):
                raise ValueError("Invalid evidence member")
            data = z.read(entry)
            (Path(tmp) / entry.filename).write_bytes(data)
        return checked_run(suite, Path(tmp))


def checked_run(suite, run):
    raw = (run / "environment.json").read_text(encoding="utf-8")
    if SECRET.search(raw):
        raise ValueError("Remove credentials before submitting")
    config = json.loads(raw)["config"]
    validate_profile(config["profile"])
    score = evaluate(suite, run, check=True)
    if not score["complete"] or score["scope"] != "public":
        raise ValueError("Complete Public evidence required")
    return config, score


def client():
    from huggingface_hub import HfApi, get_token

    if not get_token():
        raise ValueError("Sign in with hf auth login before transferring evidence")
    return HfApi(endpoint="https://huggingface.co", token=True)


def private(api, repo, revision=None):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
        raise ValueError("Supply an existing private dataset as owner/name")
    info = api.dataset_info(repo, revision=revision)
    if info.private is not True or info.id != repo:
        raise ValueError("Refusing an unverified or public dataset")
    if not re.fullmatch("[0-9a-f]{40}", info.sha or "") or (revision and info.sha != revision):
        raise ValueError("Dataset revision mismatch")
    return info.sha


def download(api, repo, revision, digest):
    if not re.fullmatch("[0-9a-f]{64}", digest) or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("Expected full ZIP SHA-256 and dataset commit")
    private(api, repo, revision)
    path = api.hf_hub_download(
        repo_id=repo,
        repo_type="dataset",
        revision=revision,
        filename=f"evidence/{digest}.zip",
        force_download=True,
    )
    if Path(path).stat().st_size > MAX_BYTES:
        raise ValueError("Archive too large")
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("Downloaded evidence hash mismatch")
    return data


def transfer(api, repo, data):
    parent = private(api, repo)
    digest = sha256(data).hexdigest()
    commit = api.upload_file(
        repo_id=repo,
        repo_type="dataset",
        path_or_fileobj=data,
        path_in_repo=f"evidence/{digest}.zip",
        parent_commit=parent,
        commit_message="Add checked Public evidence",
    )
    download(api, repo, commit.oid, digest)
    return commit.oid


def fetch(args, suite):
    data = download(client(), args.dataset, args.revision, args.sha256)
    with TemporaryDirectory() as tmp:
        archive = Path(tmp) / "archive.zip"
        archive.write_bytes(data)
        _, score = checked(suite, archive)
        with ZipFile(archive) as z:
            args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
            for name in FILES:
                with (args.out / name).open("xb") as file:
                    file.write(z.read(name))
                (args.out / name).chmod(0o400)
            args.out.chmod(0o500)
    return {"run_id": score["run_id"], "index": score["index"]}
