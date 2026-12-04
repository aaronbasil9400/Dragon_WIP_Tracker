"""Independent OTC-only boards; no production data is bundled."""
import csv
import datetime
import io
import json
import os
from pathlib import Path
from urllib.parse import urlparse

PRODUCTS = {"630-036-30": "TESLA HC30", "630-036-32": "TESLA HC32", "630-035-40": "TESLA HD"}
ROOT = Path(__file__).resolve().parent / "tracker_data"
STATUSES = ("PENDING", "RUNNING", "VERIFY", "PASS", "FAIL")

def parse(raw, pn):
    lines = raw.splitlines()
    idx = next((i for i,l in enumerate(lines) if "SerialNo" in l and "CustAssy" in l), None)
    if idx is None:
        raise ValueError("Missing MES headers")
    reader = csv.DictReader(io.StringIO("\n".join(lines[idx:])), delimiter="\t" if "\t" in lines[idx] else ",")
    rows = {}
    seen = set()
    for row in reader:
        row = {k.strip(): str(v or "").strip() for k,v in row.items() if k and isinstance(v, (str,type(None)))}
        sn = row.get("SerialNo")
        if not sn:
            continue
        if row.get("CustAssy") != pn:
            raise ValueError("Wrong PN in import")
        if sn in seen:
            raise ValueError("Duplicate serial number")
        seen.add(sn)
        if row.get("Last State") in ("OTC_TEST", "OTC [NDF]") or row.get("UnitState") in ("QC: OTC_TEST", "BET_DEBUG: OTC [NDF]"):
            rows[sn] = row
    if not seen:
        raise ValueError("No valid MES rows")
    return rows

def load(pn):
    path = ROOT / (pn + ".json")
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"units": {}, "events": [], "version": 0}

def save(pn, state):
    ROOT.mkdir(exist_ok=True)
    path = ROOT / (pn + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)

def change(state, action, data, pn):
    if data.get("version") != state["version"]:
        raise ValueError("Board changed; refresh and retry")
    units = state["units"]
    ts = datetime.datetime.now().isoformat(timespec="seconds")
    if action == "sync":
        rows = parse(data.get("raw", ""), pn)
        if not rows and not data.get("confirm_empty"):
            raise ValueError("No OTC units; confirm empty snapshot explicitly")
        for sn,u in units.items():
            u["active"] = sn in rows
        for sn,row in rows.items():
            u = units.setdefault(sn, {"status":"PENDING","tech":"","note":"","updated":""})
            u.update(mes=row, active=True)
        event = {"action":"sync","count":len(rows)}
    elif action == "update":
        sn = data.get("sn")
        if sn not in units or not units[sn]["active"]:
            raise ValueError("Unknown or inactive serial")
        status = data.get("status")
        if status not in STATUSES:
            raise ValueError("Invalid OTC status")
        tech, note = data.get("tech",""), data.get("note","")
        if not isinstance(tech,str) or not isinstance(note,str) or not tech.strip():
            raise ValueError("Technician name required")
        u = units[sn]
        event = {"action":"update","sn":sn,"old":u["status"],"new":status,"tech":tech,"note":note}
        u.update(status=status,tech=tech,note=note,updated=ts)
    else:
        raise ValueError("Unknown action")
    state["events"].append(dict(event, ts=ts))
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
        state = load(pn)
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
                save(pn,state)
                handler._send_json(200,state)
            except (ValueError,TypeError) as exc:
                handler._send_json(400,{"error":str(exc)})
        else:
            handler.send_error(404)
    return True
