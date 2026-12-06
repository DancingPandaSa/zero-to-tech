"""Frozen copies of earlier symptom-extractor rule versions, for side-by-side benchmarks.

Input:   a version name ("v2" or "v3").
Process: check each archived file against the SHA-256 recorded in
         tests/fixtures/blind/MANIFEST.json, then load it as a separate module.
Output:  the archived module; call its extract(text) like the current one.

The files in v2/ and v3/ are byte-for-byte copies and must never be edited: they are the
evidence behind the published v2/v3 benchmark numbers. The archived extractor imports
`from services import symptom_lexicon`, so that one import is pointed at the archived
lexicon while the extractor loads, then restored.
"""

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import services

ARCHIVE = Path(__file__).resolve().parent
MANIFEST = ARCHIVE.parents[1] / "tests" / "fixtures" / "blind" / "MANIFEST.json"
FILES = ("symptom_extractor.py", "symptom_lexicon.py")


def expected_hashes(version: str) -> dict[str, str]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    key = {"v3": "rules_frozen_before_writing", "v2": "baseline_rules"}[version]
    return {name: manifest[key][f"services/{name}"] for name in FILES}


def verify(version: str) -> None:
    for name, expected in expected_hashes(version).items():
        actual = hashlib.sha256((ARCHIVE / version / name).read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError(f"stage=load_archived_extractor version={version} file={name} "
                               f"reason=hash_mismatch expected={expected[:12]} actual={actual[:12]}")


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_extractor(version: str) -> ModuleType:
    verify(version)
    folder = ARCHIVE / version
    lexicon = _load(f"extractor_{version}_lexicon", folder / "symptom_lexicon.py")
    saved_module = sys.modules.get("services.symptom_lexicon")
    saved_attribute = getattr(services, "symptom_lexicon", None)
    sys.modules["services.symptom_lexicon"] = lexicon
    services.symptom_lexicon = lexicon
    try:
        return _load(f"extractor_{version}", folder / "symptom_extractor.py")
    finally:
        if saved_module is None:
            sys.modules.pop("services.symptom_lexicon", None)
        else:
            sys.modules["services.symptom_lexicon"] = saved_module
        if saved_attribute is None:
            delattr(services, "symptom_lexicon")
        else:
            services.symptom_lexicon = saved_attribute
