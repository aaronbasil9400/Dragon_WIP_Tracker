#!/usr/bin/env python3
"""
RAIDEN 640-423-20 OTC WIP Local Server
Zero external dependencies (Python 3.8+ standard library only).
Run: python server.py
Access on LAN: http://<HOST_PC_IP>:8080
"""

import csv
import datetime
import io
import json
import os
import re
import socket
import threading
import tesla_tracker
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "wip_state.json")
EVENT_LOG_FILE = os.path.join(BASE_DIR, "wip_event_log.jsonl")
HTML_FILE = os.path.join(BASE_DIR, "index.html")
LOCK = threading.Lock()

TARGET_QUEUES = {"OTC_TEST", "OTC [NDF]"}

INITIAL_RAW_WIP = """640-423-20 RAIDEN FULL HLA WIP Status
Last updated 01-Dec-2026 07:00:07 AM

Assembly	CustAssy	Description	Rev	Eco	WorkOrder	SerialNo	StagingDate	WO Age	CurrentStatus	UnitState	Last State	DateTime	NonMovingDay	TmartSlot	Blocked
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS033377	50A756D	2026-10-16 09:06:01.630	46	Processing	QC: OTC_TEST	OTC_TEST	2026-12-01 05:51:51.793	0		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS034084	50A1D86	2026-11-07 07:41:46.640	24	Processing	QC: OTC_TEST	OTC_TEST	2026-11-25 16:02:29.173	6		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS034084	50A1D87	2026-11-06 21:01:49.467	25	Processing	QC: OTC_TEST	OTC_TEST	2026-12-01 05:51:58.323	0		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS036934	50A3DB4	2026-11-13 20:27:24.030	18	Processing	QC: OTC_TEST	OTC_TEST	2026-11-30 17:02:26.190	1		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS036934	50A6014	2026-11-30 21:08:37.967	1	Processing	QC: OTC_TEST	OTC_TEST	2026-12-01 05:51:56.087	0		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAS036934	50A781E	2026-11-15 21:23:11.003	16	Processing	QC: OTC_TEST	OTC_TEST	2026-11-28 05:41:27.233	3		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006769	508AA0D	2026-06-13 08:40:46.890	171	Processing	QC: OTC_TEST	OTC_TEST	2026-12-01 05:51:53.997	0		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006781	507FBE6	2026-07-19 12:28:27.730	135	Processing	QC: OTC_TEST	OTC_TEST	2026-12-01 05:51:49.623	0		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006781	5086E59	2026-07-22 00:54:46.267	132	Processing	QC: OTC_TEST	OTC_TEST	2026-11-25 02:40:15.370	6		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006781	50A02D8	2026-06-25 01:09:26.157	159	Processing	QC: OTC_TEST	OTC_TEST	2026-11-26 16:53:41.743	5		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006781	50A1D0C	2026-11-04 01:36:01.127	27	Processing	QC: OTC_TEST	OTC_TEST	2026-11-30 17:02:29.557	1		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006781	50A48E9	2026-10-15 12:31:41.440	47	Processing	QC: OTC_TEST	OTC_TEST	2026-11-27 03:51:07.533	4		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006821	50A1D5C	2026-11-04 20:41:47.910	27	Processing	QC: OTC_TEST	OTC_TEST	2026-11-30 17:02:27.790	1		
TDN-640-423-20	640-423-20	ELEC-MECH, RAIDEN FULL HLA, FO	2527		TAZ006821	50A4E7C	2026-09-10 12:08:30.590	82	Processing	BET_DEBUG: OTC [NDF]	OTC [NDF]	2026-11-30 13:36:15.713	1		"""


def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def append_event_log(event_type, sn="", work_order="", mes_queue="", station="", old_val="", new_val="", tech="", note="", client_ip="", details=""):
    entry = {
        "ts": now_str(),
        "date": datetime.datetime.now().strftime("%Y-%m-%d"),
        "event": event_type,
        "sn": sn,
        "work_order": work_order,
        "mes_queue": mes_queue,
        "station": station,
        "old_val": old_val,
        "new_val": new_val,
        "tech": tech,
        "note": note,
        "client_ip": client_ip,
        "details": details,
    }
    with open(EVENT_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_event_logs(start_date="", end_date="", limit=1000):
    if not os.path.exists(EVENT_LOG_FILE):
        return []
    events = []
    with open(EVENT_LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
                ev_date = ev.get("date") or ev.get("ts", "")[:10]
                if start_date and ev_date < start_date:
                    continue
                if end_date and ev_date > end_date:
                    continue
                events.append(ev)
            except json.JSONDecodeError:
                continue
    return events[-limit:] if limit else events


def parse_mes_wip(raw_text):
    lines = [line.rstrip("\r\n") for line in raw_text.splitlines() if line.strip()]
    mes_timestamp = "Unknown"
    for line in lines[:5]:
        m = re.search(r"Last updated\s+(.+)", line, re.IGNORECASE)
        if m:
            mes_timestamp = m.group(1).strip()
            break

    header_idx = next((i for i, l in enumerate(lines) if "SerialNo" in l and "WorkOrder" in l), None)
    if header_idx is None:
        raise ValueError("Invalid MES WIP format: 'SerialNo' and 'WorkOrder' header not found.")

    delimiter = "\t" if "\t" in lines[header_idx] else ","
    reader = csv.DictReader(io.StringIO("\n".join(lines[header_idx:])), delimiter=delimiter)

    extracted = []
    for row in reader:
        clean_row = {k.strip(): (v.strip() if v else "") for k, v in row.items() if k}
        sn = clean_row.get("SerialNo", "")
        last_state = clean_row.get("Last State", "")
        unit_state = clean_row.get("UnitState", "")

        matched_queue = None
        if last_state in TARGET_QUEUES:
            matched_queue = last_state
        elif "OTC [NDF]" in unit_state:
            matched_queue = "OTC [NDF]"
        elif "OTC_TEST" in unit_state:
            matched_queue = "OTC_TEST"

        if sn and matched_queue:
            try:
                non_moving = int(clean_row.get("NonMovingDay") or 0)
            except ValueError:
                non_moving = 0
            try:
                wo_age = int(clean_row.get("WO Age") or 0)
            except ValueError:
                wo_age = 0

            extracted.append({
                "Assembly": clean_row.get("Assembly", ""),
                "CustAssy": clean_row.get("CustAssy", ""),
                "Rev": clean_row.get("Rev", ""),
                "WorkOrder": clean_row.get("WorkOrder", ""),
                "SerialNo": sn,
                "StagingDate": clean_row.get("StagingDate", ""),
                "WOAge": wo_age,
                "CurrentStatus": clean_row.get("CurrentStatus", ""),
                "UnitState": unit_state,
                "LastState": matched_queue,
                "DateTime": clean_row.get("DateTime", ""),
                "NonMovingDay": non_moving,
            })

    return mes_timestamp, extracted


def load_state():
    if not os.path.exists(STATE_FILE):
        mes_ts, records = parse_mes_wip(INITIAL_RAW_WIP)
        state = {
            "version": 1,
            "mes_updated_at": mes_ts,
            "last_sync_at": now_str(),
            "active_sns": [r["SerialNo"] for r in records],
            "units": {
                r["SerialNo"]: {
                    "mes": r,
                    "stations": {"ML": "", "HP": "", "PT": ""},
                    "tech": "",
                    "note": "",
                    "updated_at": "",
                    "reentry_flag": False,
                    "first_seen_mes_dt": r["DateTime"],
                    "active": True,
                }
                for r in records
            },
        }
        save_state(state)
        append_event_log(
            "INIT_SEED",
            details=f"Initialized board with {len(records)} active OTC units (MES: {mes_ts})",
        )
        return state

    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    tmp_file = STATE_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp_file, STATE_FILE)


def smart_merge_wip(state, raw_text, client_ip=""):
    mes_ts, records = parse_mes_wip(raw_text)
    if not records:
        raise ValueError("No OTC_TEST or OTC [NDF] records found in pasted WIP data.")

    incoming_map = {r["SerialNo"]: r for r in records}
    units = state.setdefault("units", {})

    summary = {"retained": 0, "new": 0, "archived": 0, "reentry": 0}

    for sn, unit in units.items():
        if unit.get("active", True) and sn not in incoming_map:
            unit["active"] = False
            unit["archived_at"] = now_str()
            summary["archived"] += 1
            st = unit.get("stations", {})
            append_event_log(
                "UNIT_ARCHIVED",
                sn=sn,
                work_order=unit.get("mes", {}).get("WorkOrder", ""),
                mes_queue=unit.get("mes", {}).get("LastState", ""),
                tech=unit.get("tech", ""),
                note=unit.get("note", ""),
                client_ip=client_ip,
                details=f"Exited OTC queue (ML:{st.get('ML') or '-'}, HP:{st.get('HP') or '-'}, PT:{st.get('PT') or '-'})",
            )

    for sn, mes_row in incoming_map.items():
        if sn in units:
            unit = units[sn]
            prev_mes_dt = unit.get("mes", {}).get("DateTime", "")
            has_station_progress = any(unit.get("stations", {}).values())
            was_archived = not unit.get("active", True)

            if (was_archived and has_station_progress) or (
                has_station_progress
                and prev_mes_dt
                and mes_row["DateTime"] > prev_mes_dt
                and (
                    unit["stations"].get("PT") == "FAIL"
                    or unit["stations"].get("HP") == "FAIL"
                    or unit["stations"].get("ML") == "FAIL"
                )
            ):
                unit["reentry_flag"] = True
                summary["reentry"] += 1
                append_event_log(
                    "UNIT_REENTRY",
                    sn=sn,
                    work_order=mes_row.get("WorkOrder", ""),
                    mes_queue=mes_row.get("LastState", ""),
                    client_ip=client_ip,
                    details=f"Re-entered OTC queue at {mes_row.get('DateTime', '')}",
                )

            unit["mes"] = mes_row
            unit["active"] = True
            summary["retained"] += 1
        else:
            units[sn] = {
                "mes": mes_row,
                "stations": {"ML": "", "HP": "", "PT": ""},
                "tech": "",
                "note": "",
                "updated_at": "",
                "reentry_flag": False,
                "first_seen_mes_dt": mes_row["DateTime"],
                "active": True,
            }
            summary["new"] += 1
            append_event_log(
                "UNIT_ENTERED",
                sn=sn,
                work_order=mes_row.get("WorkOrder", ""),
                mes_queue=mes_row.get("LastState", ""),
                client_ip=client_ip,
                details=f"New unit entered {mes_row.get('LastState', '')}",
            )

    state["active_sns"] = list(incoming_map.keys())
    state["mes_updated_at"] = mes_ts
    state["last_sync_at"] = now_str()
    state["version"] = state.get("version", 1) + 1
    save_state(state)

    append_event_log(
        "WIP_SYNC",
        client_ip=client_ip,
        details=f"MES {mes_ts} | Retained: {summary['retained']}, New: {summary['new']}, Archived: {summary['archived']}, Re-entry: {summary['reentry']}",
    )
    return summary


class WIPRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        return

    def _client_ip(self):
        return self.client_address[0] if self.client_address else ""

    def _send_json(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if tesla_tracker.route(self, LOCK, "GET"):
            return
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html", "/raiden"):
            page = os.path.join(BASE_DIR, "home.html") if parsed.path == "/" else HTML_FILE
            if not os.path.exists(page):
                self.send_error(404, "index.html not found next to server.py")
                return
            with open(page, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if parsed.path == "/api/state":
            with LOCK:
                state = load_state()
            self._send_json(200, state)
            return

        if parsed.path == "/api/logs":
            qs = parse_qs(parsed.query)
            start_date = qs.get("start", [""])[0]
            end_date = qs.get("end", [""])[0]
            with LOCK:
                load_state()
                events = read_event_logs(start_date=start_date, end_date=end_date, limit=5000)
            self._send_json(200, {"ok": True, "events": events})
            return

        self.send_error(404, "Not Found")

    def do_POST(self):
        if tesla_tracker.route(self, LOCK, "POST"):
            return
        parsed = urlparse(self.path)
        content_len = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_len).decode("utf-8") if content_len else "{}"
        try:
            data = json.loads(raw_body)
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON"})
            return

        client_ip = self._client_ip()

        with LOCK:
            state = load_state()

            if parsed.path == "/api/update_unit":
                sn = data.get("sn")
                unit = state.get("units", {}).get(sn)
                if not unit:
                    self._send_json(404, {"error": f"SerialNo {sn} not found"})
                    return

                wo = unit.get("mes", {}).get("WorkOrder", "")
                mq = unit.get("mes", {}).get("LastState", "")

                if "station" in data and "status" in data:
                    st = data["station"]
                    new_status = data["status"]
                    if st in ("ML", "HP", "PT") and new_status in ("", "PASS", "VERIFY", "FAIL"):
                        # Rule 1: ML must be PASS before HP or PT can be set
                        if st in ("HP", "PT") and new_status != "" and unit["stations"].get("ML") != "PASS":
                            self._send_json(
                                400,
                                {"error": f"Sequential rule: ML must PASS before marking {st}."},
                            )
                            return

                        # Rule 2: If sibling station (HP or PT) already FAILED, unit goes to debug — subsequent test not needed
                        if st == "HP" and new_status != "" and unit["stations"].get("PT") == "FAIL":
                            self._send_json(
                                400,
                                {"error": "Debug routing: PT already FAILED — HP test not needed."},
                            )
                            return
                        if st == "PT" and new_status != "" and unit["stations"].get("HP") == "FAIL":
                            self._send_json(
                                400,
                                {"error": "Debug routing: HP already FAILED — PT test not needed."},
                            )
                            return

                        old_status = unit["stations"].get(st, "")
                        if old_status != new_status:
                            unit["stations"][st] = new_status
                            append_event_log(
                                "STATION_CHANGE",
                                sn=sn,
                                work_order=wo,
                                mes_queue=mq,
                                station=st,
                                old_val=old_status or "PENDING",
                                new_val=new_status or "PENDING",
                                tech=unit.get("tech", ""),
                                note=unit.get("note", ""),
                                client_ip=client_ip,
                            )

                            # If ML is no longer PASS, clear downstream HP/PT
                            if st == "ML" and new_status != "PASS":
                                for downstream in ("HP", "PT"):
                                    prev_ds = unit["stations"].get(downstream, "")
                                    if prev_ds:
                                        unit["stations"][downstream] = ""
                                        append_event_log(
                                            "STATION_CHANGE",
                                            sn=sn,
                                            work_order=wo,
                                            mes_queue=mq,
                                            station=downstream,
                                            old_val=prev_ds,
                                            new_val="LOCKED",
                                            tech=unit.get("tech", ""),
                                            client_ip=client_ip,
                                            details=f"Auto-cleared {downstream} because ML changed to {new_status or 'PENDING'}",
                                        )

                            # If HP or PT is marked FAIL, clear any unmarked/pending sibling (only clear if sibling was set, log debug bypass)
                            if st in ("HP", "PT") and new_status == "FAIL":
                                sibling = "PT" if st == "HP" else "HP"
                                prev_sib = unit["stations"].get(sibling, "")
                                if prev_sib and prev_sib != "PASS":
                                    unit["stations"][sibling] = ""
                                    append_event_log(
                                        "STATION_CHANGE",
                                        sn=sn,
                                        work_order=wo,
                                        mes_queue=mq,
                                        station=sibling,
                                        old_val=prev_sib,
                                        new_val="SKIPPED_DEBUG",
                                        tech=unit.get("tech", ""),
                                        client_ip=client_ip,
                                        details=f"Skipped {sibling} — {st} FAILED (sent to debug)",
                                    )

                if "tech" in data or "note" in data:
                    old_tech = unit.get("tech", "")
                    old_note = unit.get("note", "")
                    new_tech = data.get("tech", old_tech).strip()
                    new_note = data.get("note", old_note).strip()
                    if old_tech != new_tech or old_note != new_note:
                        unit["tech"] = new_tech
                        unit["note"] = new_note
                        append_event_log(
                            "NOTE_UPDATED",
                            sn=sn,
                            work_order=wo,
                            mes_queue=mq,
                            tech=new_tech,
                            note=new_note,
                            client_ip=client_ip,
                            details=f"Tech: {new_tech or '-'} | Note: {new_note or '-'}",
                        )

                if data.get("clear_reentry"):
                    unit["reentry_flag"] = False

                if data.get("reset_stations"):
                    prev = dict(unit["stations"])
                    unit["stations"] = {"ML": "", "HP": "", "PT": ""}
                    unit["reentry_flag"] = False
                    append_event_log(
                        "STATIONS_RESET",
                        sn=sn,
                        work_order=wo,
                        mes_queue=mq,
                        tech=unit.get("tech", ""),
                        client_ip=client_ip,
                        details=f"Reset from ML:{prev.get('ML') or '-'}, HP:{prev.get('HP') or '-'}, PT:{prev.get('PT') or '-'}",
                    )

                unit["updated_at"] = now_str()
                state["version"] = state.get("version", 1) + 1
                save_state(state)
                self._send_json(200, {"ok": True, "state": state})
                return

            if parsed.path == "/api/sync_wip":
                raw_wip = data.get("raw_wip", "")
                try:
                    summary = smart_merge_wip(state, raw_wip, client_ip=client_ip)
                    self._send_json(200, {"ok": True, "summary": summary, "state": state})
                except ValueError as exc:
                    self._send_json(400, {"error": str(exc)})
                return

        self.send_error(404, "Not Found")


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    load_state()
    lan_ip = get_lan_ip()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), WIPRequestHandler)
    print("==========================================================")
    print(" RAIDEN 640-423-20 OTC WIP Server Running")
    print(f" Local URL : http://localhost:{PORT}")
    print(f" Floor LAN : http://{lan_ip}:{PORT}")
    print(f" State DB  : {STATE_FILE}")
    print(f" Audit Log : {EVENT_LOG_FILE}")
    print("==========================================================")
    server.serve_forever()
