"""Restore pinned inputs without regenerating manifests or their retrieval dates."""

import argparse
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path
from urllib.request import Request, urlopen

from policy_gap.completion_run import ROOT, assert_original_freeze


def restore(records: list[dict], destination: Path, archive: Path | None) -> None:
    for record in records:
        relative = Path(record["path"])
        target = destination / relative
        if not target.resolve().is_relative_to(destination.resolve() / "data"):
            raise ValueError(f"Unexpected cache path {relative}")
        if target.exists():
            payload = target.read_bytes()
        elif archive:
            payload = (archive / relative).read_bytes()
        elif record.get("url", "").startswith("https://"):
            time.sleep(1)
            with urlopen(
                Request(record["url"], headers={"User-Agent": "PolicyGap research"}),
                timeout=40,
            ) as response:
                payload = response.read()
        else:
            raise ValueError(
                f"Private input {relative} requires ARCHIVE pointing to the original project root"
            )
        if hashlib.sha256(payload).hexdigest() != record["sha256"]:
            raise ValueError(
                f"Hash mismatch for {relative}. Restore the registered vintage from ARCHIVE."
            )
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            temp = Path(handle.name)
            try:
                handle.write(payload)
                handle.flush()
                os.link(temp, target)
            finally:
                temp.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "scope", choices=["original", "completion", "strengthening", "all"]
    )
    args = parser.parse_args()
    assert_original_freeze()
    archive = os.getenv("ARCHIVE")
    for group in ("original", "completion", "strengthening"):
        if args.scope in ("all", group):
            folder = ROOT / "data/metadata"
            if group != "original":
                folder /= group
            items = json.loads((folder / "manifest.json").read_text())
            restore(items, ROOT, Path(archive).expanduser() if archive else None)
            print(f"{group}: verified {len(items)} registered payloads")
