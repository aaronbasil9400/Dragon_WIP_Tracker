"""Shared JSON persistence. Server callers hold the request lock during writes."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parent
STORE_FILE = ROOT / "wip_data.json"
RAIDEN_PN = "640-423-20"


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _write_store(document):
    temporary = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=STORE_FILE.parent,
            prefix=f".{STORE_FILE.name}.", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(document, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(STORE_FILE)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def migrate(tesla_part_numbers):
    """Import legacy files once, retaining the originals as backups."""
    if STORE_FILE.exists():
        return

    products = {}
    raiden_path = ROOT / "wip_state.json"
    audit_path = ROOT / "wip_event_log.jsonl"
    if raiden_path.exists() or audit_path.exists():
        raiden = _read_json(raiden_path) if raiden_path.exists() else {}
        with_audit = audit_path.read_text(encoding="utf-8-sig").splitlines() if audit_path.exists() else []
        raiden["events"] = [json.loads(line) for line in with_audit if line.strip()]
        products[RAIDEN_PN] = raiden

    for pn in tesla_part_numbers:
        path = ROOT / "tracker_data" / f"{pn}.json"
        products[pn] = _read_json(path) if path.exists() else {"units": {}, "events": [], "version": 0}

    _write_store({"products": products})


def load_board(pn):
    return _read_json(STORE_FILE)["products"].get(pn, {})


def save_board(pn, state):
    document = _read_json(STORE_FILE)
    document["products"][pn] = state
    _write_store(document)
