#!/usr/bin/env python3
"""
Google Maps Lead Scraper - Admin Panel (runs only on your own computer).

    python admin_panel.py            -> opens http://127.0.0.1:8765 in your browser

What you get:
  * a form: niche, location, country, max listings, fast mode, show real Chrome window
  * LIVE VIEW: frames of the Playwright browser while it works, with the
    current step, the page URL and an orange outline on what it is reading
  * live log + progress bar, the last extracted lead highlighted
  * results table with filters (rating, reviews, website, phone, email, label ...),
    sorting, CSV/Excel download (also of just the filtered rows)
  * past runs saved in the runs/ folder

No extra packages: it uses Python's built-in web server.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
import traceback
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import maps_leads as ml  # noqa: E402
import sources  # noqa: E402

RUNS_DIR = HERE / "runs"
RUNS_DIR.mkdir(exist_ok=True)
HOST, PORT = "127.0.0.1", 8765


# ==========================================================================
# Run state (one run at a time)
# ==========================================================================

class PanelHooks(ml.Hooks):
    def __init__(self, state: "State", live: bool = True):
        self.s = state
        self.live = live
        self._last_shot = 0.0

    def log(self, msg: str) -> None:
        self.s.add_log(msg)

    def progress(self, **info) -> None:
        row = info.pop("row", None)
        with self.s.lock:
            self.s.progress.update({k: v for k, v in info.items() if v is not None})
            if row is not None:
                self.s.live_rows.append(row)
                self.s.last_row = row

    def should_stop(self) -> bool:
        return self.s.stop_flag.is_set()

    def shot(self, page, force: bool = False) -> None:
        if not self.live:
            return
        now = time.time()
        if not force and now - self._last_shot < 0.6:
            return
        self._last_shot = now
        try:
            img = page.screenshot(type="jpeg", quality=55, timeout=4000)
        except Exception:
            return
        with self.s.lock:
            self.s.frame = img
            self.s.frame_ver += 1
            try:
                self.s.progress["page_url"] = page.url
            except Exception:
                pass


class State:
    def __init__(self):
        self.lock = threading.RLock()
        self.stop_flag = threading.Event()
        self.thread: threading.Thread | None = None
        self.reset()

    def reset(self):
        self.running = False
        self.run_id = ""
        self.logs: list[str] = []
        self.progress = {"stage": "idle", "done": 0, "total": 0, "current": "", "url": "", "page_url": ""}
        self.live_rows: list[dict] = []
        self.last_row: dict | None = None
        self.frame: bytes | None = None
        self.frame_ver = 0
        self.rows_ver = 0
        self.error = ""

    def add_log(self, msg: str):
        line = f"{datetime.now().strftime('%H:%M:%S')}  {msg}"
        with self.lock:
            self.logs.append(line)
            if len(self.logs) > 5000:
                self.logs = self.logs[-4000:]
        if self.run_id:
            try:
                with open(RUNS_DIR / self.run_id / "log.txt", "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            except Exception:
                pass


STATE = State()


def run_job(params: dict):
    s = STATE
    run_dir = RUNS_DIR / s.run_id
    try:
        query = params["query"].strip()
        loc = params.get("location", "").strip()
        full_query = f"{query} in {loc}" if loc else query
        meta = {"id": s.run_id, "query": query, "location": loc, "full_query": full_query,
                "country": params.get("country", "IN").upper(), "max": int(params.get("max", 30)),
                "source": params.get("source", "google_maps"), "view": params.get("view", "live"),
                "fast": bool(params.get("fast")),
                "verify": bool(params.get("verify", True)),
                "started": datetime.now().isoformat(timespec="seconds"), "status": "running"}
        (run_dir / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        ml.log(f"[panel] run started: {full_query} | source {meta['source']} | view {meta['view']} | max {meta['max']}")

        rows = sources.run_source(meta["source"], query, loc, min(meta["max"], 120),
                                  mode="chrome" if meta["view"] == "chrome" else "headless",
                                  details=not meta["fast"], slow=float(params.get("slow", 1.0)))
        (run_dir / "raw.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        if rows and meta["verify"]:
            rows = ml.verify(rows, meta["country"])
        elif rows:
            rows = ml.verify(rows, meta["country"], offline=True)
        ml.write_csv(rows, run_dir / "leads.csv")
        ml.write_xlsx(rows, run_dir / "leads.xlsx")
        (run_dir / "results.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        hot = sum(1 for r in rows if r.get("lead_label") == "HOT")
        meta.update(status="stopped" if s.stop_flag.is_set() else "done", count=len(rows), hot=hot,
                    finished=datetime.now().isoformat(timespec="seconds"))
        (run_dir / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
        with s.lock:
            s.live_rows = rows
            s.rows_ver += 1
            s.progress.update(stage="finished" if meta["status"] == "done" else "stopped",
                              done=len(rows), total=len(rows), current=f"{len(rows)} leads, {hot} HOT")
        ml.log(f"[panel] finished: {len(rows)} leads, {hot} HOT. Saved in runs/{s.run_id}/")
    except BaseException as e:  # includes SystemExit from a missing Playwright
        msg = f"{type(e).__name__}: {e}"
        s.error = msg
        ml.log(f"[panel] ERROR {msg}")
        ml.log(traceback.format_exc().strip().splitlines()[-1])
        with s.lock:
            s.progress.update(stage="error", current=msg)
        try:
            m = json.loads((run_dir / "meta.json").read_text(encoding="utf-8"))
            m.update(status="error", error=msg)
            (run_dir / "meta.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
        except Exception:
            pass
    finally:
        with s.lock:
            s.running = False
        ml.set_hooks(None)


def start_run(params: dict) -> tuple[bool, str]:
    s = STATE
    with s.lock:
        if s.running:
            return False, "a run is already going"
        if not params.get("query", "").strip():
            return False, "enter what to search, e.g. dentist"
        s.reset()
        s.stop_flag.clear()
        slug = ml.slug(f"{params.get('query', '')} {params.get('location', '')}")
        s.run_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{slug}"
        (RUNS_DIR / s.run_id).mkdir(parents=True, exist_ok=True)
        s.running = True
        ml.set_hooks(PanelHooks(s, live=params.get("view", "live") != "background"))
        s.thread = threading.Thread(target=run_job, args=(params,), daemon=True)
        s.thread.start()
    return True, s.run_id


def list_runs() -> list[dict]:
    out = []
    for d in sorted(RUNS_DIR.iterdir(), key=lambda x: x.name, reverse=True):
        mf = d / "meta.json"
        if d.is_dir() and mf.exists():
            try:
                out.append(json.loads(mf.read_text(encoding="utf-8")))
            except Exception:
                pass
    return out[:100]


# ==========================================================================
# HTTP
# ==========================================================================

SAFE_ID = re.compile(r"^[A-Za-z0-9_\-]+$")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # keep the console quiet
        pass

    def _send(self, code=200, body=b"", ctype="application/json", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        u = urlparse(self.path)
        path = u.path
        if path == "/":
            return self._send(200, (HERE / "panel.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/api/state":
            q = dict(p.split("=", 1) for p in u.query.split("&") if "=" in p)
            since = int(q.get("log", 0) or 0)
            rows_since = int(q.get("rows", 0) or 0)
            s = STATE
            with s.lock:
                total_logs = len(s.logs)
                start = since if since <= total_logs else 0
                return self._json({
                    "running": s.running, "run_id": s.run_id, "error": s.error,
                    "progress": s.progress, "frame_ver": s.frame_ver,
                    "log_from": start, "logs": s.logs[start:], "log_total": total_logs,
                    "rows_total": len(s.live_rows), "rows_ver": s.rows_ver,
                    "rows": s.live_rows[rows_since:] if rows_since <= len(s.live_rows) else s.live_rows,
                    "rows_from": rows_since if rows_since <= len(s.live_rows) else 0,
                    "last_row": s.last_row,
                })
        if path == "/api/frame.jpg":
            with STATE.lock:
                img = STATE.frame
            if not img:
                return self._send(204, b"", "image/jpeg")
            return self._send(200, img, "image/jpeg")
        if path == "/api/runs":
            return self._json(list_runs())
        m = re.match(r"^/api/runs/([^/]+)$", path)
        if m and SAFE_ID.match(m.group(1)):
            d = RUNS_DIR / m.group(1)
            for name in ("results.json", "raw.json"):
                if (d / name).exists():
                    rows = json.loads((d / name).read_text(encoding="utf-8"))
                    return self._json({"rows": rows, "meta": json.loads((d / "meta.json").read_text(encoding="utf-8"))})
            return self._json({"rows": [], "meta": {}}, 404)
        m = re.match(r"^/download/([^/]+)/(leads\.csv|leads\.xlsx|log\.txt)$", path)
        if m and SAFE_ID.match(m.group(1)):
            f = RUNS_DIR / m.group(1) / m.group(2)
            if f.exists():
                ctype = {"csv": "text/csv; charset=utf-8", "txt": "text/plain; charset=utf-8",
                         "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}[f.suffix[1:]]
                return self._send(200, f.read_bytes(), ctype,
                                  {"Content-Disposition": f'attachment; filename="{m.group(1)}_{f.name}"'})
        return self._send(404, b'{"error":"not found"}')

    def do_POST(self):
        path = urlparse(self.path).path
        # only accept requests from this panel's own page
        origin = self.headers.get("Origin", "")
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost"):
            return self._json({"ok": False, "error": "forbidden"}, 403)
        length = int(self.headers.get("Content-Length", 0) or 0)
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            data = {}
        if path == "/api/start":
            ok, msg = start_run(data)
            return self._json({"ok": ok, "run_id" if ok else "error": msg})
        if path == "/api/stop":
            STATE.stop_flag.set()
            STATE.add_log("[panel] stop requested, finishing the current step ...")
            return self._json({"ok": True})
        return self._send(404, b'{"error":"not found"}')


def main():
    port = PORT
    for a in sys.argv[1:]:
        if a.isdigit():
            port = int(a)
    try:
        srv = ThreadingHTTPServer((HOST, port), Handler)
    except OSError:
        print(f"Port {port} is busy. Maybe the panel is already open: http://{HOST}:{port}")
        print(f"Or start on another port:  python admin_panel.py {port + 1}")
        return
    url = f"http://{HOST}:{port}"
    print(f"Google Maps Lead Scraper panel running at {url}  (close this window to stop it)")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
