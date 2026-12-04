"""Tesla boards with sequential OTC and PV testing."""
import csv
import datetime
import io
import json
from pathlib import Path
from urllib.parse import urlparse
import wip_store

PRODUCTS = {"630-036-30": "TESLA HC30", "630-036-32": "TESLA HC32", "630-035-40": "TESLA HD"}
STATUSES = ("PENDING", "RUNNING", "VERIFY", "PASS", "FAIL")
PART_NUMBER_DASHES = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2013": "-", "\u2212": "-"})

def parse(raw, pn):
    lines = raw.splitlines()
    idx = next((i for i,l in enumerate(lines) if "SerialNo" in l and "CustAssy" in l), None)
    if idx is None:
        raise ValueError("Missing FlexFlow headers")
    reader = csv.DictReader(io.StringIO("\n".join(lines[idx:]).lstrip("\ufeff")), delimiter="\t" if "\t" in lines[idx] else ",")
    rows = {}
    seen = set()
    for row in reader:
        row = {k.strip(): str(v or "").strip() for k,v in row.items() if k and isinstance(v, (str,type(None)))}
        sn = row.get("SerialNo")
        if not sn:
            continue
        imported_pn = row.get("CustAssy", "")
        if not imported_pn:
            continue
        if imported_pn.translate(PART_NUMBER_DASHES) != pn:
            raise ValueError(
                f"Wrong PN on line {idx + reader.line_num}: expected CustAssy {pn}, found {imported_pn!r}."
            )
        if sn in seen:
            raise ValueError("Duplicate serial number")
        seen.add(sn)
        if row.get("Last State") in ("OTC_TEST", "OTC [NDF]") or row.get("UnitState") in ("QC: OTC_TEST", "BET_DEBUG: OTC [NDF]"):
            rows[sn] = row
    if not seen:
        raise ValueError(f"No valid FlexFlow rows with CustAssy {pn}. Rows with a blank CustAssy are skipped.")
    return rows

def change(state, action, data, pn):
    if data.get("version") != state["version"]:
        raise ValueError("Board changed; refresh and retry")
    units = state["units"]
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    cleared_pv = None
    if action == "sync":
        rows = parse(data.get("raw", ""), pn)
        if not rows and not data.get("confirm_empty"):
            raise ValueError("No OTC units; confirm empty snapshot explicitly")
        for sn,u in units.items():
            u["active"] = sn in rows
        for sn,row in rows.items():
            u = units.setdefault(sn, {"status":"PENDING","pv_status":"PENDING","tech":"","note":"","updated":""})
            u.update(mes=row, active=True)
        event = {"action":"sync","count":len(rows)}
    elif action == "update":
        sn = data.get("sn")
        if sn not in units or not units[sn]["active"]:
            raise ValueError("Unknown or inactive serial")
        u = units[sn]
        if not any(field in data for field in ("status", "tech", "note")):
            raise ValueError("No changes supplied")
        station = data.get("station", "OTC_TEST")
        if station not in ("OTC_TEST", "PV"):
            raise ValueError("Unknown Tesla station")
        key = "pv_status" if station == "PV" else "status"
        previous = u.get(key, "PENDING")
        status = data.get("status", previous)
        if status not in STATUSES or (station == "PV" and status == "RUNNING"):
            raise ValueError("Invalid station status")
        if station == "PV" and "status" in data and status != "PENDING" and u["status"] != "PASS":
            raise ValueError("OTC must PASS before marking PV")
        tech = data.get("tech", u["tech"])
        note = data.get("note", u["note"])
        if not isinstance(tech, str) or not isinstance(note, str):
            raise ValueError("Technician and remark must be text")
        event = {
            "action": "update", "sn": sn, "old": previous, "new": status,
            "tech": tech, "note": note,
        }
        if "status" in data:
            event["station"] = station
            u[key] = status
            if station == "OTC_TEST" and status != "PASS":
                previous_pv = u.get("pv_status", "PENDING")
                if previous_pv != "PENDING":
                    u["pv_status"] = "PENDING"
                    cleared_pv = {
                        "action": "auto_clear", "sn": sn, "station": "PV",
                        "old": previous_pv, "new": "PENDING", "ts": ts,
                    }
        u.update(tech=tech, note=note, updated=ts)
    else:
        raise ValueError("Unknown action")
    state["events"].append(dict(event, ts=ts))
    if cleared_pv is not None:
        state["events"].append(cleared_pv)
    state["version"] += 1
    return state

def route(handler, lock, method):
    parts = urlparse(handler.path).path.strip("/").split("/")
    if len(parts) < 2 or parts[0] != "tesla" or parts[1] not in PRODUCTS:
        return False
    pn = parts[1]
    if method == "GET" and len(parts) == 2:
        body = (Path(__file__).resolve().parent / "tesla.html").read_bytes()
        handler.send_response(200)
        handler.send_header("Content-Type","text/html; charset=utf-8")
        handler.send_header("Content-Length",str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
        return True
    if len(parts) != 3:
        handler.send_error(404)
        return True
    with lock:
        state = wip_store.load_board(pn) or {"units": {}, "events": [], "version": 0}
        if method == "GET" and parts[2] == "state":
            handler._send_json(200,state)
        elif method == "POST" and parts[2] in ("sync","update"):
            try:
                size = int(handler.headers.get("Content-Length",0))
                if not 0 < size <= 10_000_000:
                    raise ValueError("Invalid request size")
                data = json.loads(handler.rfile.read(size))
                if not isinstance(data,dict):
                    raise ValueError("Expected JSON object")
                change(state,parts[2],data,pn)
                wip_store.save_board(pn, state)
                handler._send_json(200,state)
            except (ValueError,TypeError) as exc:
                handler._send_json(400,{"error":str(exc)})
        else:
            handler.send_error(404)
    return True
