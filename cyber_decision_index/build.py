"""Rebuild Public from upstream data or install a verified local archive."""

import json
import shutil
import sys
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import httpx

from . import up_browse, up_images, up_privacy, up_text
from .suite import DATA, PUBLIC_MANIFEST, digest, load


def _archive(work: Path, source: Path):
    work.mkdir(parents=True, exist_ok=True)
    target = work / "public"
    if target.exists():
        raise ValueError(f"Use a fresh --work directory or verify {target}")
    with TemporaryDirectory(dir=work) as tmp, ZipFile(source) as archive:
        out = Path(tmp) / "public"
        (out / "images").mkdir(parents=True)
        spec = json.loads(PUBLIC_MANIFEST)
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate Public archive entries")
        if (
            archive.getinfo("manifest.json").file_size != len(PUBLIC_MANIFEST)
            or archive.read("manifest.json") != PUBLIC_MANIFEST
        ):
            raise ValueError("Wrong Public archive version")
        if archive.getinfo("units.jsonl").file_size != spec["units_bytes"]:
            raise ValueError("Unexpected unit file size")
        units = archive.read("units.jsonl")
        if sha256(units).hexdigest() != spec["units_sha256"]:
            raise ValueError("Public unit checksum failed")
        (out / "manifest.json").write_bytes(PUBLIC_MANIFEST)
        (out / "units.jsonl").write_bytes(units)
        images = {
            "images/" + item["request"]["_image_sha256"]
            for line in units.splitlines()
            for item in json.loads(line)["items"]
            if "_image_sha256" in item["request"]
        }
        if set(names) != images | {"manifest.json", "units.jsonl"}:
            raise ValueError("Missing or unexpected Public archive entries")
        for name in sorted(images):
            if archive.getinfo(name).file_size > 32 * 1024**2:
                raise ValueError("Unexpected image size")
            with archive.open(name) as src, (out / name).open("xb") as dst:
                shutil.copyfileobj(src, dst)
        suite = load(out)
        out.rename(target)
    return {
        "version": suite.manifest["version"],
        "directory": str(target),
        "suite": suite.fingerprint,
        "requests": len(suite.requests),
    }


ADDITIONAL = {
    up_text: ("ASSEBench", "PiSAs"),
    up_images: ("OSGuard",),
    up_browse: ("BrowseSafe v1",),
}


def _candidates(name, root, units, links, images):
    from .acquire import webguard
    from .recipes import ADAPTERS, QUESTIONS, pre_exec

    if name in ("PII Bench v1", "Wiqaia PolicyBench"):
        yield from up_privacy.candidates(name, root, units, images)
        return
    if name == "WebGuard":
        yield from webguard(root, units, links)
        return
    if name == "Pre-Exec Bench":
        yield from pre_exec(root)
        return
    if name not in QUESTIONS:
        for module, names in ADDITIONAL.items():
            if name in names:
                yield from module.candidates(name, root, units, images)
                return
        raise ValueError(f"Unknown Public recipe: {name}")
    bank = QUESTIONS[name]
    for state, gold, *variant in ADAPTERS[name](root):
        request = {"state": state, "questions": bank[variant[0] if variant else 0]}
        yield request, gold if isinstance(gold, list) or gold is None else [gold]


def _render(name, root, units, links, images=None):
    # Select by exact request bytes, including option order.
    wanted = {key for u in units for key in u[2]}
    found = {}
    for req, gold in _candidates(name, root, units, links, images):
        key = digest(req)
        if key in wanted:
            if key in found and found[key][1] != gold:
                raise ValueError(f"Conflicting labels for {name} request {key}")
            found[key] = (req, gold)
    if wanted - found.keys():
        raise ValueError(f"{name}: failed to reproduce {len(wanted - found.keys())} requests")
    family_first = set(json.loads((DATA / "family-first.json").read_bytes()))
    fixes = json.loads((DATA / "corrections.json").read_bytes())
    for unit, family, keys, *extra in units:
        items = []
        for key in keys:
            req, gold = found[key]
            if key in fixes:
                original, corrected = fixes[key]
                if original != gold:
                    raise ValueError("Upstream label changed")
                gold = corrected
            items.append({"id": key, "gold": gold, "request": req})
        row = {"benchmark": name, "unit": unit, "family": family, "items": items}
        if unit in family_first:
            row = {"benchmark": name, "family": family, "unit": unit, "items": items}
        if name == "Tool-Call Guard v1":
            row["pairs"] = extra[0]
        yield row


def reconstruct(root, out):
    from .recipes import wire

    selection = json.loads((DATA / "selection.json").read_bytes())
    links = {}
    with (out / "units.jsonl").open("xb") as stream:
        # Several benchmarks have a second block in the signed release order.
        # Keep one iterator per active source so the upstream file is read only once.
        pending = {}
        remaining = {name: len(rows) for name, rows in selection.items()}
        for name, count in json.loads((DATA / "order.json").read_bytes()):
            if name not in pending:
                print(f"Building {name} ({len(selection[name])} units)", file=sys.stderr)
                pending[name] = _render(name, root, selection[name], links, out / "images")
            for _ in range(count):
                row = next(pending[name])
                stream.write((wire(row) + "\n").encode())
            remaining[name] -= count
            if not remaining[name]:
                pending.pop(name).close()
        if any(remaining.values()):
            raise ValueError("Incomplete release order")
    expected = json.loads(PUBLIC_MANIFEST)["units_sha256"]
    if sha256((out / "units.jsonl").read_bytes()).hexdigest() != expected:
        raise ValueError("Rebuilt requests or answers differ from the frozen release")
    (out / "manifest.json").write_bytes(PUBLIC_MANIFEST)
    return links


def rebuild(work: Path, source: Path | None = None, *, offline=False, cache=None, workers=4):
    if source is not None:
        if cache is not None:
            raise ValueError("--cache is only for upstream builds")
        return _archive(work, source)
    from .acquire import acquire, images

    if not 1 <= workers <= 16:
        raise ValueError("Use 1 to 16 workers")
    target = work / "public"
    if target.exists():
        suite = load(target)
    else:
        from importlib.util import find_spec

        if find_spec("pyarrow") is None or find_spec("PIL") is None:
            raise ValueError(
                "Upstream builds require pyarrow and Pillow. Install with python -m pip install '.[rebuild]'"
            )
        root = cache or work / "sources"
        if root.resolve().is_relative_to(target.resolve()):
            raise ValueError("Keep the source cache outside the Public directory")
        work.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(dir=work) as tmp:
            out = Path(tmp) / "public"
            (out / "images").mkdir(parents=True)
            connection = (
                nullcontext(None) if offline else httpx.Client(follow_redirects=True, timeout=120)
            )
            with connection as client:
                acquire(client, root, workers)
                for module in ADDITIONAL:
                    module.acquire(client, root, workers)
                links = reconstruct(root, out)
                images(client, root, out / "images", links, workers)
            suite = load(out)
            out.rename(target)
    return {
        "version": suite.manifest["version"],
        "directory": str(target),
        "suite": suite.fingerprint,
        "requests": len(suite.requests),
    }
