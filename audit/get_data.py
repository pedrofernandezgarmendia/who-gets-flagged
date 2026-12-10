"""Download the ProPublica COMPAS two-year file at a pinned revision and verify its checksum.

Raw row-level data is NOT committed to this repository (it contains names and dates of
birth, and the source repository states no reuse/redistribution license). Run:

    python -m audit.get_data

The file is written to data/raw/compas-scores-two-years.csv (git-ignored).
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "propublica/compas-analysis"
REVISION = "bafff5da3f2e45eca6c2d5055faad269defd135a"  # master HEAD, committed 2017-06-13
FILENAME = "compas-scores-two-years.csv"
URL = f"https://raw.githubusercontent.com/{REPO}/{REVISION}/{FILENAME}"
SHA256 = "c451db85908b2f7fef1d83203bedf6b71ecda0d5af468d82ae62178f91d0cc7d"

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / FILENAME


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_data(download: bool = True) -> Path:
    if not RAW_PATH.exists():
        if not download:
            raise FileNotFoundError(f"{RAW_PATH} missing. Run: python -m audit.get_data")
        RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
        print(f"Downloading {URL}")
        urllib.request.urlretrieve(URL, RAW_PATH)
    digest = sha256(RAW_PATH)
    if digest != SHA256:
        raise ValueError(f"Checksum mismatch for {RAW_PATH}: {digest} != {SHA256}")
    print(f"OK {RAW_PATH.relative_to(ROOT)} sha256={digest}")
    return RAW_PATH


if __name__ == "__main__":
    try:
        ensure_data()
    except Exception as exc:  # pragma: no cover
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
