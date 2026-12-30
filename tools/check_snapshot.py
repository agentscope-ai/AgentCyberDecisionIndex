"""Check a history-free initial commit archive against the reviewed tracked files."""

import argparse
import stat
from pathlib import Path
from zipfile import ZipFile

import check_distribution


def verify(path, root):
    tracked = check_distribution.source(root)
    check_distribution.check(tracked, allow_readme_assets=True)
    with ZipFile(path) as archive:
        records = [f for f in archive.infolist() if not f.is_dir()]
        if sorted(f.filename for f in records) != sorted(tracked):
            raise ValueError("Incorrect source inventory")
        for entry in records:
            expected = tracked[entry.filename]
            if (
                stat.S_ISLNK(entry.external_attr >> 16)
                or entry.file_size != len(expected)
                or archive.read(entry) != expected
            ):
                raise ValueError("Source snapshot mismatch")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    verify(cli.parse_args().archive, Path(__file__).resolve().parents[1])
