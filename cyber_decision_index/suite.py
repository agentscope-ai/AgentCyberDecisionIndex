"""Read a content-pinned Agent Cyber Index bundle without loading images into RAM."""

import json
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

DATA = Path(__file__).parent / "data" / "v1.0"
PUBLIC_SPEC = DATA / "public.json"

PUBLIC_MANIFEST = PUBLIC_SPEC.read_bytes()
VERSION = json.loads(PUBLIC_MANIFEST)["version"]
# Pin the maintainer bundle without shipping its inventory.
PRIVATE_MANIFEST_SHA256 = "09dd2147e9ffd0544e13fe32a4291ae1f135ca357d087a28368ad3f0379b7523"
Key = tuple[str, str]
Unit = tuple[str, list[tuple[Key, list[str]]]]


def digest(value) -> str:
    # Criteria order is visible to the engine.
    return sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def question(request):
    (item,) = request["questions"].items()
    return item


def image_bytes(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing image {expected}")
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Invalid image digest {expected}")
    if data.startswith(b"\x89PNG"):
        return "png", data
    if data.startswith(b"\xff\xd8"):
        return "jpeg", data
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp", data
    raise ValueError("Unsupported image encoding")


@dataclass
class Suite:
    manifest: dict
    requests: dict[Key, dict]
    labels: dict[str, list[Unit]]
    images: Path | None = None
    edges: dict = field(default_factory=dict)

    @property
    def fingerprint(self):
        return digest(self.manifest)


def load(directory: Path, *, private=False) -> Suite:
    scope = "private" if private else "public"
    data = (directory / "manifest.json").read_bytes()
    verified = (
        sha256(data).hexdigest() == PRIVATE_MANIFEST_SHA256 if private else data == PUBLIC_MANIFEST
    )
    if not verified:
        raise ValueError(f"Expected the Agent Cyber Index {scope.title()} manifest")
    spec = json.loads(data)
    if spec["version"] != VERSION or spec["scope"] != scope:
        raise ValueError("Unexpected release or split")
    if private and "registry" in spec:
        spec.update(scoring_units=spec["units"], planned_judgments=spec["requests"])
        spec["benchmarks"] = {
            name: {
                **row,
                "metric": "page_balanced_accuracy" if name == "BrowseSafe v1" else row["method"],
            }
            for name, row in spec.pop("registry").items()
        }
        spec["benchmarks"]["ToolSafe"]["baseline"] = "episode_uniform_three"
    content = (directory / "units.jsonl").read_bytes()
    if sha256(content).hexdigest() != spec["units_sha256"]:
        raise ValueError("Mismatched units.jsonl")
    requests, labels, units, images = {}, {}, set(), set()
    links = {}
    for line in content.splitlines():
        unit = json.loads(line)
        name = unit["benchmark"]
        if unit["unit"] in units or not unit["items"]:
            raise ValueError("Duplicate or empty scoring unit")
        units.add(unit["unit"])
        members = []
        for item in unit["items"]:
            req, key = item["request"], (name, item["id"])
            if (
                digest(req) != key[1]
                or not item["gold"]
                or not set(item["gold"]) <= set(question(req)[1]["criteria"])
            ):
                raise ValueError(f"Invalid request or answer set in {name}")
            if "_image_sha256" in req:
                images.add(req["_image_sha256"])
            requests[key] = req
            members.append((key, item["gold"]))
        if "pairs" in unit:
            links[tuple(k[1] for k, _ in members)] = unit["pairs"]
        labels.setdefault(name, []).append((unit["family"], members))
    if (
        {k: len(v) for k, v in labels.items()}
        != {k: b["units"] for k, b in spec["benchmarks"].items()}
        or len(requests) != spec["planned_judgments"]
        or len(units) != spec["scoring_units"]
    ):
        raise ValueError("Invalid bundle coverage")
    for h in images:
        image_bytes(directory / "images" / h, h)
    return Suite(spec, requests, labels, directory / "images", links)
