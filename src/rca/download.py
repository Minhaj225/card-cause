"""Download CFPB narratives-archive ZIPs into data/raw/ and log them in MANIFEST.csv.

Design:
- Resumable: a partial download is kept as `<name>.part` and continued with an HTTP
  Range request. A file is only renamed to its final name once its size matches the
  server's Content-Length.
- Idempotent: a finished file whose size matches the server is skipped.
- MANIFEST.csv records file name, export number, URL, bytes, SHA-256 and download time,
  so later steps (and reviewers) can verify the raw inputs.

Usage:  python -m rca.download              # all exports in settings.yaml
        python -m rca.download --only 16    # one or more export numbers
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from rca.config import export_files, load_settings, project_path

log = logging.getLogger(__name__)

MANIFEST_FIELDS = ["export_no", "file_name", "url", "bytes", "sha256", "downloaded_at_utc"]
CHUNK = 1 << 20  # 1 MiB
# No custom User-Agent: the CDN returns 403 for unknown UA strings but accepts
# Python's default one (checked 2026-12-14).


def _remote_size(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return int(resp.headers["Content-Length"])


def sha256_of(path: Path) -> str:
    """SHA-256 hex digest of a file, read in chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


def download_one(url: str, dest: Path) -> Path:
    """Download `url` to `dest`, resuming from `dest.part` if present."""
    total = _remote_size(url)
    if dest.exists() and dest.stat().st_size == total:
        log.info("skip %s (already complete, %d bytes)", dest.name, total)
        return dest

    part = dest.with_suffix(dest.suffix + ".part")
    have = part.stat().st_size if part.exists() else 0
    if have > total:  # stale partial file: start over
        part.unlink()
        have = 0
    headers: dict[str, str] = {}
    if have:
        headers["Range"] = f"bytes={have}-"
        log.info("resume %s at %d / %d bytes", dest.name, have, total)
    else:
        log.info("download %s (%d bytes)", dest.name, total)

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as resp:
        if have and resp.status != 206:  # server ignored Range: restart cleanly
            have = 0
            mode = "wb"
        else:
            mode = "ab" if have else "wb"
        with open(part, mode) as fh:
            while chunk := resp.read(CHUNK):
                fh.write(chunk)

    got = part.stat().st_size
    if got != total:
        raise OSError(f"{dest.name}: got {got} bytes, expected {total}; re-run to resume")
    part.rename(dest)
    return dest


def _read_manifest(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as fh:
        return {row["file_name"]: row for row in csv.DictReader(fh)}


def _write_manifest(path: Path, rows: dict[str, dict[str, str]]) -> None:
    ordered = sorted(rows.values(), key=lambda r: int(r["export_no"]))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(ordered)


def run(only: list[int] | None = None) -> None:
    """Download the selected exports (default: all in settings.yaml) and update MANIFEST."""
    base = load_settings()["source"]["base_url"].rstrip("/")
    raw_dir = project_path("raw_dir")
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = project_path("manifest")
    manifest = _read_manifest(manifest_path)

    files = export_files()
    selected = sorted(only) if only else sorted(files)
    unknown = [n for n in selected if n not in files]
    if unknown:
        raise SystemExit(f"Export number(s) not in settings.yaml: {unknown}")

    for no in selected:
        name = files[no]
        url = f"{base}/{name}"
        dest = download_one(url, raw_dir / name)
        size = dest.stat().st_size
        entry = manifest.get(name)
        if entry and int(entry["bytes"]) == size and entry.get("sha256"):
            log.info("manifest ok for %s", name)
            continue
        digest = sha256_of(dest)
        manifest[name] = {
            "export_no": str(no),
            "file_name": name,
            "url": url,
            "bytes": str(size),
            "sha256": digest,
            "downloaded_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        _write_manifest(manifest_path, manifest)
        log.info("%s  %d bytes  sha256=%s", name, size, digest)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--only", type=int, nargs="+", help="export numbers to download")
    args = parser.parse_args()
    run(args.only)


if __name__ == "__main__":
    main()
