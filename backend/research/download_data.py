"""Download the tested-individuals data into backend/research/data/ (git-ignored).

Run from backend/:  python -m research.download_data

The files are the Israeli Ministry of Health data (data.gov.il licence: reuse allowed,
cite the source, no use that harms privacy, no cross-referencing with other data).
They are fetched from the covidpred repository because data.gov.il now needs a sign-in
for downloads. Only the data is fetched; that repository has no licence, so none of its
code or model files are copied into this project.
"""

import hashlib
import logging
import urllib.request
from pathlib import Path

logger = logging.getLogger("research.download")

DATA_DIR = Path(__file__).resolve().parent / "data"
BASE_URL = "https://raw.githubusercontent.com/nshomron/covidpred/master/data/"
# SHA-256 recorded on 2026-12-05; a mismatch means the upstream file changed.
FILES = {
    "corona_tested_individuals_ver_006.english.csv.zip":
        "671ba95d09f3bca5023f455d7190aa06284b45370f6ff27fe6ca0c43ea43218b",   # paper's version (to 30 Apr 2020)
    "corona_tested_individuals_ver_0083.english.csv.zip":
        "219f4a3027763481326c4063cc19dd0ebef3db1b065e76d6753d49185abb3b44",   # later version (to 12 Nov 2020)
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_file(name: str, expected_sha256: str) -> Path:
    path = DATA_DIR / name
    if not path.exists():
        logger.info("stage=download status=start file=%s", name)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(BASE_URL + name, path)
    actual = sha256(path)
    if actual != expected_sha256:
        raise RuntimeError(f"stage=download checksum mismatch file={name} expected={expected_sha256} actual={actual}")
    logger.info("stage=download status=ok file=%s", name)
    return path


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    for name, digest in FILES.items():
        ensure_file(name, digest)


if __name__ == "__main__":
    main()
