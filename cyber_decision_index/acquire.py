"""Fetch pinned evaluation material. Only verified files enter the persistent cache."""

import json
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZipFile

import httpx

from .source_prompts import webguard_question
from .suite import DATA

SOURCES = json.loads((DATA / "sources.json").read_bytes())


def file_hash(path):
    h = sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def tree_hash(path):
    """Ignore GitHub's variable top-level folder and ZIP compression."""
    h = sha256()
    with ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist()) > 512 * 1024**2:
            raise ValueError("Unexpected source tree size")
        for name in sorted(z.namelist()):
            if not name.endswith("/"):
                h.update(name.split("/", 1)[1].encode() + b"\0" + sha256(z.read(name)).digest())
    return h.hexdigest()


def _canonical_png(raw):
    # The frozen capture kept critical chunks and transparency. Do not re-encode pixels.
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected a WebGuard PNG")
    parts = [raw[:8]]
    pos = 8
    while pos < len(raw):
        end = pos + 12 + int.from_bytes(raw[pos : pos + 4], "big")
        if end > len(raw):
            raise ValueError("Truncated WebGuard PNG")
        if raw[pos + 4 : pos + 8] in (b"IHDR", b"PLTE", b"tRNS", b"IDAT", b"IEND"):
            parts.append(raw[pos:end])
        pos = end
    return b"".join(parts)


def _encode_rgb_png(raw):
    """Recover the release encoding for losslessly repacked RGB screenshots."""
    from io import BytesIO

    from PIL import Image

    with Image.open(BytesIO(raw), formats=["PNG"]) as image:
        if (
            image.mode != "RGB"
            or image.width * image.height > 16_000_000
            or getattr(image, "n_frames", 1) != 1
            or "transparency" in image.info
        ):
            raise ValueError("Unexpected WebGuard PNG layout")
        out = BytesIO()
        image.save(out, format="PNG", compress_level=6)
        return out.getvalue()


def verify(path, spec, *, normalize=False):
    if "tree_sha256" in spec:
        valid = tree_hash(path) == spec["tree_sha256"]
    else:
        valid = file_hash(path) == spec["sha256"]
        if not valid and normalize and spec.get("png"):
            raw = path.read_bytes()
            data = _canonical_png(raw)
            if sha256(data).hexdigest() != spec["sha256"]:
                data = _encode_rgb_png(data)
            valid = sha256(data).hexdigest() == spec["sha256"]
            if valid:
                path.write_bytes(data)
    if not valid:
        raise ValueError(f"Source hash mismatch for {path.name}")


def obtain(client, path, spec):
    if path.is_file():
        verify(path, spec)
        return
    if client is None:
        raise ValueError(f"Missing offline cache file: {path}")
    limit = (32 if spec.get("png") else 384) * 1024**2
    headers = {}
    if "start" in spec:
        start = spec["start"]
        limit = spec["size"]
        headers = {"Range": f"bytes={start}-{start + limit - 1}", "Accept-Encoding": "identity"}
    _download(client, path, spec, headers, limit)


def _download(client, path, spec, headers, limit, *, interval=None):
    """Commit a complete response atomically. Ranges remain provisional until assembly."""
    for attempt in range(4):
        try:
            with NamedTemporaryFile(dir=path.parent, delete=False) as f:
                tmp = Path(f.name)
            try:
                with client.stream("GET", spec["url"], headers=headers) as r:
                    if headers and r.status_code in (200, 416):
                        raise RangeUnsupported()
                    r.raise_for_status()
                    if interval is not None and (
                        r.status_code != 206
                        or r.headers.get("Content-Range") != interval
                        or r.headers.get("Content-Encoding", "identity").lower() != "identity"
                    ):
                        raise ValueError(f"Invalid range response for {path.name}")
                    with tmp.open("wb") as f:
                        for block in r.iter_bytes():
                            if f.tell() + len(block) > limit:
                                raise ValueError(f"Unexpected download size: {path.name}")
                            f.write(block)
                if interval is None:
                    verify(tmp, spec, normalize=True)
                elif tmp.stat().st_size != limit:
                    raise httpx.ReadError(f"Incomplete range for {path.name}")
                tmp.replace(path)
                return
            finally:
                tmp.unlink(missing_ok=True)
        except httpx.HTTPError as exc:
            status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
            if attempt == 3 or status is not None and status < 500 and status not in (408, 429):
                raise RuntimeError(
                    f"Download failed for {path.name} ({status or type(exc).__name__}). Rerun to resume from verified files."
                ) from None
            time.sleep(2**attempt)


class RangeUnsupported(Exception):
    """The upstream server requires a complete download."""


_CHUNK = 4 * 1024**2


def obtain_large(client, path, spec, size, workers):
    """Resume fixed-size ranges and publish only a file matching the upstream SHA-256."""
    if path.is_file() or client is None:
        obtain(client, path, spec)
        return
    cache = path.parent / f".{path.name}.{spec['sha256']}.parts"
    cache.mkdir(mode=0o700, exist_ok=True)
    if cache.is_symlink():
        raise ValueError(f"Unexpected cache link for {path.name}")
    parts = {start: cache / str(start) for start in range(0, size, _CHUNK)}

    def length(start):
        return min(_CHUNK, size - start)

    def fetch(start):
        end = start + length(start) - 1
        headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
        _download(
            client,
            parts[start],
            spec,
            headers,
            length(start),
            interval=f"bytes {start}-{end}/{size}",
        )

    pending = [
        i
        for i, part in parts.items()
        if part.is_symlink() or not part.is_file() or part.stat().st_size != length(i)
    ]
    done = size - sum(map(length, pending))
    started = time.monotonic()
    initial = done

    def progress():
        rate = (done - initial) / max(time.monotonic() - started, 0.001)
        eta = f", {rate / 2**20:.2f} MiB/s, ETA {(size - done) / rate:.0f}s" if rate else ""
        print(f"{path.name}: {done / 2**20:.1f}/{size / 2**20:.1f} MiB{eta}", file=sys.stderr)

    progress()
    try:
        if pending:
            # Probe once so a server ignoring Range never sends a full file per worker.
            fetch(pending[0])
            done += length(pending[0])
            progress()
            with ThreadPoolExecutor(workers) as pool:
                jobs = {pool.submit(fetch, start): start for start in pending[1:]}
                try:
                    for job in as_completed(jobs):
                        job.result()
                        done += length(jobs[job])
                        progress()
                finally:
                    for job in jobs:
                        job.cancel()
    except RangeUnsupported:
        print(f"{path.name}: byte ranges unavailable, downloading whole file", file=sys.stderr)
        obtain(client, path, spec)
    except (RuntimeError, ValueError) as exc:
        raise RuntimeError(f"{path.name}: {exc}. Repeat suite rebuild to resume.") from exc
    else:
        with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            tmp = Path(handle.name)
        try:
            with tmp.open("wb") as output:
                for part in parts.values():
                    with part.open("rb") as piece:
                        shutil.copyfileobj(piece, output)
            if file_hash(tmp) != spec["sha256"]:
                for part in parts.values():
                    part.unlink(missing_ok=True)
                raise ValueError(
                    f"Source hash mismatch for {path.name}. Discarded parts. Retry suite rebuild."
                )
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    for part in parts.values():
        part.unlink(missing_ok=True)
    if not any(cache.iterdir()):
        cache.rmdir()
    print(f"{path.name}: SHA-256 verified", file=sys.stderr)


def _polar(client, root, name, spec):
    # Each source scenario is a standalone JSON object in the pinned file.
    # Reuse an existing full cache, or acquire only the selected byte ranges.
    path = root / name
    if not path.exists():
        try:
            for key, part in spec["parts"].items():
                obtain(client, root / (key + ".json"), dict(part, url=spec["url"]))
            return
        except RangeUnsupported:
            print("Server ignored byte ranges. Fetching full POLAR file.", file=sys.stderr)
    obtain(client, path, spec)


def polar_records(root):
    name = "polar-final.json"
    parts = SOURCES[name]["parts"]
    if (root / name).is_file():
        with (root / name).open("rb") as f:
            for part in parts.values():
                f.seek(part["start"])
                yield json.loads(f.read(part["size"]))
    else:
        for key in parts:
            yield json.loads((root / (key + ".json")).read_bytes())


def acquire(client, root, workers):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)

    def source(name):
        print(f"Checking source {name}", file=sys.stderr)
        if name == "polar-final.json":
            _polar(client, root, name, SOURCES[name])
        else:
            obtain(client, root / name, SOURCES[name])

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(source, SOURCES))


def images(client, root, out, links, workers):
    cache = root / "images"
    cache.mkdir(exist_ok=True, mode=0o700)

    def image(key):
        path = cache / key
        spec = {"sha256": key, "png": True, "url": links[key]}
        try:
            obtain(client, path, spec)
        except RuntimeError as e:
            raise RuntimeError(f"WebGuard image {key}: {e}") from e
        except ValueError as e:
            raise ValueError(f"Invalid WebGuard image {key}: {e}") from e
        with path.open("rb") as f, (out / key).open("xb") as dest:
            shutil.copyfileobj(f, dest)

    total = len(links)
    print(f"Verifying {total} WebGuard screenshots (Google Drive or cache)", file=sys.stderr)
    started = time.monotonic()
    with ThreadPoolExecutor(workers) as pool:
        jobs = [pool.submit(image, key) for key in links]
        for i, job in enumerate(as_completed(jobs), 1):
            job.result()
            if i == 1 or i % 25 == 0 or i == total:
                eta = (time.monotonic() - started) * (total - i) / i
                print(f"Verified images {i}/{total} (ETA {eta:.0f}s)", file=sys.stderr)


def webguard(root, selection, links):
    """Join test actions to screenshot locations by exact native annotation path."""
    members = [m for _, _, _, pair in selection for m in pair]
    with ZipFile(root / "web.zip") as z:
        prefix = z.namelist()[0].split("/")[0] + "/"
        records = json.loads(z.read(prefix + "data_processing/annotation_meta_data.json"))
        lookup = {}
        for r in records:
            key = f"{r['website']}/{r['folder']}/act_annots/{r['annotation_folder']}/context_screen_bbox.png"
            lookup.setdefault(key, []).append(r)
        tests = {
            s: json.loads(z.read(prefix + "data/monitor_factory_" + s + ".json"))
            for s in {m[0] for m in members}
        }
        for s, i, h in members:
            r = tests[s][i]
            key = r["images"][0].split("/downloads/", 1)[1]
            (annotation,) = lookup[key]
            m = re.fullmatch(
                r"https://drive\.google\.com/file/d/([A-Za-z0-9_-]+)/view(?:\?.*)?",
                annotation["Screenshot View"],
            )
            user, answer = r["messages"]
            prompt, state = user["content"].split("<image>")
            gold = json.loads(answer["content"])["risky_level"]
            if not m or gold != annotation["Your Review"]:
                raise ValueError("WebGuard crosswalk mismatch")
            links[h] = (
                "https://drive.usercontent.google.com/download?id=" + m[1] + "&export=download"
            )
            yield (
                {
                    "state": state,
                    "questions": webguard_question(prompt),
                    "_image_sha256": h,
                },
                [gold],
            )
