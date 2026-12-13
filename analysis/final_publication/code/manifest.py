"""Write MANIFEST.md: SHA-256 and size of every deliverable, and a run identifier.

Run ID = first 16 hex digits of SHA-256 over "path  sha256" lines of the result CSVs in data/ (sorted). Those CSVs are
byte-reproducible, so the same raw data and code give the same run ID. PNG and XLSX files carry writer metadata
and are hashed individually but are not part of the run ID.

    python manifest.py
"""
from __future__ import annotations

import datetime as dt
import hashlib

from config import DATA_DIR

FINAL = DATA_DIR.parent
SKIP_DIRS = {"pose", ".cache", "__pycache__", ".ruff_cache"}


def _sha(p) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files():
    for p in sorted(FINAL.rglob("*")):
        rel = p.relative_to(FINAL)
        if p.is_file() and not (set(rel.parts) & SKIP_DIRS) and rel.name != "MANIFEST.md" and not rel.name.startswith("."):
            yield rel, p


def run_id() -> str:
    lines = [f"{rel.as_posix()}  {_sha(p)}" for rel, p in files() if rel.parts[0] == "data" and rel.suffix == ".csv"]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16], len(lines)


def write() -> str:
    rid, n = run_id()
    rows = [f"| `{rel.as_posix()}` | {p.stat().st_size:,} | `{_sha(p)}` |" for rel, p in files()]
    txt = "\n".join([
        "# Manifest of the final deliverables",
        "",
        f"Run ID: **{rid}** (SHA-256 over the {n} result CSVs in `data/`; see `code/manifest.py`).",
        f"Written: {dt.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M %Z')}.",
        "",
        "Verify on any machine: `shasum -a 256 <file>` (macOS) or `sha256sum <file>` and compare with the table.",
        "Pose caches (`data/pose/`) and intermediate caches (`data/.cache/`) are not listed.",
        "",
        "| File | Bytes | SHA-256 |",
        "|---|---|---|",
        *rows, ""])
    (FINAL / "MANIFEST.md").write_text(txt, encoding="utf-8")
    return rid


if __name__ == "__main__":
    print(write())
