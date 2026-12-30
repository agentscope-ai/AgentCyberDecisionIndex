"""Only stage the exact website bytes reviewed for the selected release."""

import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile

# Retain approved pins for rollback. Remove revoked versions.
APPROVED = {
    "v1.0.0": "fefac505d66618910e942ca9bf3cb78ee655e919fae89608199c7eb5826f101b",
}


def stage(tag, archive, dest):
    if tag not in APPROVED:
        raise ValueError("Unapproved release")
    with ZipFile(archive) as z:
        if sorted(z.namelist()) != [".nojekyll", "index.html"]:
            raise ValueError("Unexpected site inventory")
        if z.getinfo(".nojekyll").file_size or z.getinfo("index.html").file_size > 20_000_000:
            raise ValueError("Invalid site size")
        page = z.read("index.html")
    if hashlib.sha256(page).hexdigest() != APPROVED[tag]:
        raise ValueError("Page does not match approved snapshot")
    dest.mkdir(exist_ok=False)
    (dest / "index.html").write_bytes(page)
    (dest / ".nojekyll").touch()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tag", choices=APPROVED)
    cli.add_argument("--check-tag", action="store_true")
    cli.add_argument("--archive", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if not args.check_tag:
        if not args.archive or not args.out:
            cli.error("Specify --archive and --out")
        stage(args.tag, args.archive, args.out)
