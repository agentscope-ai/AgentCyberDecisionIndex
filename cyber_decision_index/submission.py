"""Package only replayed Public evidence, without reading unrelated run files."""

import re
from hashlib import sha256
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile

from .profile import validate_profile
from .runner import environment, evaluate

FILES = ("environment.json", "results.jsonl", "scores.json")
SECRET = re.compile(
    r"(?i)(?:bearer\s+|://[^/\s]+@|(?:token|api[_-]?key|password|secret|authorization)[\"']?\s*[:=]|(?<![a-z0-9])(?:sk-|glpat-|ghp_|hf_|pt-)[a-z0-9_-]{16,})"
)


def package(suite, run, destination):
    if destination.exists() or destination.is_relative_to(run):
        raise ValueError("Use a new archive outside the run directory")
    files = {}
    for name in FILES:
        path = run / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected a regular {name}")
        files[name] = path.read_bytes()
    validate_profile(environment(suite, run, None)["config"].get("profile"))
    summary = evaluate(suite, run, check=True)
    if any(data != (run / name).read_bytes() for name, data in files.items()):
        raise ValueError("Run changed during packaging")
    if SECRET.search(files["environment.json"].decode()):
        raise ValueError("Possible credential in configuration. Do not submit.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent) as tmp:
        with ZipFile(tmp, "w", compression=ZIP_DEFLATED) as z:
            for name, data in files.items():
                z.writestr(name, data)
        tmp.flush()
        tmp.seek(0)
        data = tmp.read()
        with destination.open("xb") as out:
            out.write(data)
    return {
        "archive": str(destination),
        "sha256": sha256(data).hexdigest(),
        "model": summary["model"],
        "public_index": summary["index"],
        "scoring_policy": summary["scoring_policy"],
        "probability_count": summary["probability_count"],
        "run_id": summary["run_id"],
    }
