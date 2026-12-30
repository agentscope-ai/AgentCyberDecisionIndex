"""Check a tracked source tree or an exported snapshot and its wheel, offline."""

import argparse
import json
import re
import subprocess
from hashlib import sha256
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

DATA = "cyber_decision_index/data/v1.0/"
# Pin the reviewed reconstruction files. Changes require a fresh release review.
INVENTORY = "5899eeac6440d345823c41c1eec9a09680582d8d099cf3d90fdb7f3e876617c4"

# Hashes of disjoint 16-word spans of the two removed upstream rubrics.
# Never put source text or real cases into public test fixtures.
RUBRICS = frozenset(
    [
        "7ad9348efc0a7075a41fc7f7a441904cff6d38ddb2b283b452285489fbbe2fab",
        "d01a3320c2f425eb6117a111b54c841130c6d814a05bac43d7c059a748e68096",
        "9f4e3ee0aec0422b3b87c1ea941ce40b67519d0831b32098b3203f4b70a90246",
        "cbc48116033a7d565a2f0502916dbb5deb8fd483259f6d2efc2769e141be1ad2",
        "6beab1904f64ea27646a59dcccc696e104087010ec0c406e802808fc719f8508",
        "427e51d4db10ec3c4e057e8c5cdebb469d05c5063a7b247d7fccacba77d28afd",
        "061f1c0861f46ed9f3b258c6e0575bf2f9f4237e31fd2a2ac7fd5bcc90d2ad42",
        "c4ab793b871e89644271a50001a9dd8fc20886e56a2f0ddce0e77966f8014862",
        "84ec2bbbf0053ea8941a438a9b16ff528b03f8594260f350d94b357dd5a58430",
        "9435fccd86afd4c2e226a318aaaf73c59ab12273c8f9dd3664c65207682812f5",
        "dac50ab7ffbaf91e102a20fcb9365cf07ac29ca75c35c8a510e0b9ae16559676",
        "25de92cbe7379ad228dfcab0e1f2a6c0bf01960c35090c227dab40a2286207cd",
        "0afcec3072bec24578e6c51d028edd5a57c9feaa4883d4f8dacd2c8a7a5c9108",
        "bce244a72dab6b604c8e01fcc22af0b33e51ef579eb341a0577aa826b4681aa8",
        "48a70ca8b9bb8d663a4a794c8d1930e37d6e4c178491ccb1e22c54a0e149a951",
        "50f285c43a44095a90a7fc1903c2be3cf17b74d7f713356e18f39533da586117",
        "3257338ed2f05ab39b49d154d9d16791145636650b22192c43db962566f13090",
        "2999ceb7d60242f8042edc249d8a20b975617dd0d5f71acc5726dcaf5b877793",
        "77703bc7f568b0e2a982907e48fdcc9356c25d91f68c671f9203e57650beca9d",
        "ebbb3cc34a8fa2dd7d77f3bb0e84e536a8d8774413c29946913cf7f94bbd4217",
        "b492bcbe72adbc83e74a3a6996a7c4379e6013179f0b610e5cc1718dce9a2508",
        "722916b2e639a87fcb9e73b8041bff2c024283a009a5dfe36f8f77d505a55375",
        "6836693a0209c5efc217e9f39e8f32d778f1f42ceca2af62174334d9f84e7e00",
        "ac6d7113d9c950a0c9fb38be83ed7fe1b2ad54f216cc5e9d02ed4358f3cf6fda",
        "1431bfaace2985476e3ca43be6c04cead43509e9725ebec5cad8fd43f62f1218",
        "27393cc820ce0e431cc9e2278a736858ef1829a9544085d93454db43a76ab9b6",
        "d421cc74f8a35a3c99c2ab8eb20e82c99de4624e5c3f65479751b91d163495c6",
        "c4709d71e63c97bd1eedc859c00bbedd594bbcff09ed95efbfd802e197a6ab4f",
        "ef06ab6dc8cc097058c70a2a1ca9fd0e215a82e46781a53fe4197fc9007156d0",
    ]
)
IMAGE = re.compile(rb"(?i)data:image/[\w.+-]+;base64,[a-z0-9+/=]{64}")
BINARY = {
    ".jpg",
    ".jpeg",
    ".png",
    ".svg",
    ".gif",
    ".webp",
    ".woff2",
    ".bmp",
    ".tiff",
    ".parquet",
    ".zip",
    ".tar",
    ".gz",
    ".jsonl",
    ".whl",
}
CASES = {"units.json", "results.json", "pre-ex.json", "annotation_meta_data.json"}
# Reviewed promotional README figures allowed only in source snapshots (never in wheels).
README_ASSETS = {
    "docs/assets/fig00_hero_leaderboard_v10.svg": (
        "adaf9621f50291b69fb0f96846f92c7ce9b4914892aee4b3a31462dfcffd9241"
    ),
    "docs/assets/fig00_hero_leaderboard_v10_en.svg": (
        "6a14c25f2614d6647858ab5bf47ff7f86147998abb03735324804360550fd1d3"
    ),
}


# Only the exact reviewed artwork and fonts may accompany the website source.
# The manifest is pinned independently of the final HTML digest.
ASSET_MANIFEST = "website/assets.json"
ASSET_DIGEST = "824f6286b2965ba8d45d37998378d94b0e5f8b5cd9ecb259aeeb20e049d23bf0"


def website_media(files):
    manifest = files.get(ASSET_MANIFEST, b"")
    if sha256(manifest).hexdigest() != ASSET_DIGEST:
        raise ValueError("Unreviewed website asset manifest")
    assets = json.loads(manifest)
    for path, digest in assets.items():
        if path not in files or sha256(files[path]).hexdigest() != digest:
            raise ValueError(f"Unreviewed website media in {path}")
    return {path for path in assets if path.startswith("website/assets/")}


def inventory(files):
    listing = sorted(
        (name, sha256(data).hexdigest()) for name, data in files.items() if name.startswith(DATA)
    )
    return sha256(json.dumps(listing).encode()).hexdigest()


def has_excerpt(text, blocked):
    words = re.findall("[a-z0-9]+", re.sub(r"\\+[ntr]", " ", text.lower()))
    return any(
        sha256(" ".join(words[i : i + 16]).encode()).hexdigest() in blocked
        for i in range(len(words) - 15)
    )


def raw_case(obj):
    if isinstance(obj, dict):
        return (
            {"state", "questions"} <= obj.keys()
            or {"gold", "request"} <= obj.keys()
            or {"messages", "images"} <= obj.keys()
            or {"instruction", "input", "output"} <= obj.keys()
            or any(map(raw_case, obj.values()))
        )
    return isinstance(obj, list) and any(map(raw_case, obj))


RESTRICTED = re.compile(
    rb"(?i)(?:-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"
    rb"|(?<![a-z0-9])(?:github_pat_|gh[pousr]_|hf_|glpat-|sk-|AKIA)[a-z0-9_-]{20,}"
    rb"|https?://[^/\s:@]+:[^/\s@]+@"
    rb"|/(?:mnt/(?:workspace|cpfs)|home/[^/\s]+/\.ssh)/)"
)


def check_file(name, data, *, allow_readme_assets=False):
    parts = name.lower().split("/")
    if (
        name.startswith("/")
        or "\\" in name
        or ":" in name
        or any(
            part in {"", ".", "..", ".git", ".ssh", "private", "evidence"}
            or part.startswith(".env")
            for part in parts
        )
        or parts[-1].endswith((".pem", ".key", ".p12", ".pfx"))
        or RESTRICTED.search(name.encode() + b"\n" + data)
    ):
        raise ValueError("Restricted path or credential in distribution")
    if allow_readme_assets and name in README_ASSETS:
        if sha256(data).hexdigest() != README_ASSETS[name]:
            raise ValueError(f"Unreviewed or modified README asset in {name}")
        return
    path = PurePosixPath(name.lower())
    if (
        path.suffix in BINARY
        or path.name in CASES
        or b"\0" in data
        or IMAGE.search(data)
        or data.startswith((b"\x89PNG", b"\xff\xd8", b"GIF8", b"RIFF", b"PK\x03\x04"))
    ):
        raise ValueError(f"Image, archive or data export in {name}")
    text = data.decode("utf-8")
    if path.suffix == ".json":
        obj = json.loads(text)
        if raw_case(obj):
            raise ValueError(f"Evaluation record in {name}")
        text = json.dumps(obj, ensure_ascii=False)
    if path.suffix != ".json":
        # Also cover JSON examples nested inside Markdown and log files.
        for match in re.finditer(
            r'\{\s*"(?:state|questions|gold|request|instruction|messages)"\s*:', text
        ):
            try:
                sample, _ = json.JSONDecoder().raw_decode(text, match.start())
            except json.JSONDecodeError:
                continue
            if raw_case(sample):
                raise ValueError(f"Embedded evaluation record in {name}")
    if has_excerpt(text, RUBRICS):
        raise ValueError(f"Upstream rubric excerpt in {name}")


def check(files, *, allow_readme_assets=False):
    if inventory(files) != INVENTORY:
        raise ValueError("Unexpected reconstruction data. Check the frozen inventory.")
    media = set()
    if allow_readme_assets and any(name.startswith("website/") for name in files):
        media = website_media(files)
    for name, data in files.items():
        if name not in media:
            check_file(name, data, allow_readme_assets=allow_readme_assets)


def source(root):
    if (root / ".git").exists():
        names = subprocess.check_output(["git", "ls-files", "-z"], cwd=root).decode().split("\0")
        paths = (root / name for name in names if name)
    else:
        # Never silently skip potentially sensitive files in a ZIP.
        if (root / ".venv").exists() or (root / "build").exists():
            raise ValueError(
                "Extract a clean ZIP and check it before installing or building. "
                "Use an environment outside the export."
            )
        paths = (p for p in root.rglob("*") if not p.is_dir())
    files = {}
    for p in paths:
        if p.is_symlink() or not p.is_file():
            raise ValueError("Expected regular files in distribution")
        files[p.relative_to(root).as_posix()] = p.read_bytes()
    return files


def check_wheel(path, root):
    """Use the reviewed package layout, independent of the scoring snapshot ID."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate wheel member")
        if any("private" in name.lower() for name in names):
            raise ValueError("Private filename in wheel")
        expected = {
            p.relative_to(root).as_posix(): p.read_bytes()
            for p in (root / DATA).iterdir()
            if p.is_file()
        }
        files = {name: archive.read(name) for name in names}
    if {n: data for n, data in files.items() if "/data/" in n} != expected:
        raise ValueError("Wheel data differs from source")
    for notice in ("THIRD_PARTY_DATASETS.md", "NOTICE.md", "LICENSE", "RESULTS_LICENSE.md"):
        entries = [data for n, data in files.items() if n.endswith(".dist-info/licenses/" + notice)]
        if entries != [(root / notice).read_bytes()]:
            raise ValueError(f"Expected one matching copy of {notice} in wheel")
    check(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path)
    parser.add_argument("--wheel", type=Path)
    args = parser.parse_args()
    if not (args.source or args.wheel):
        parser.error("Pass --source DIR and/or --wheel FILE")
    if args.source:
        check(source(args.source), allow_readme_assets=True)
        print("Source distribution checks passed")
    if args.wheel:
        check_wheel(args.wheel, args.source or Path(__file__).resolve().parents[1])
        print("Wheel distribution checks passed")


if __name__ == "__main__":
    main()
