from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import sqlite3
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DB = ROOT / "kaam.sqlite3"

SEED_WORKERS = [
    ("w1", "Ramlal", "mistri", 800, "bazar", "9876543210", 1),
    ("w2", "Suresh", "labour", 500, "bus", "9876543211", 1),
    ("w3", "Mohan", "carpenter", 900, "mohalla", "9876543212", 1),
    ("w4", "Ashok", "plumber", 700, "station", "9876543213", 0),
    ("w5", "Vijay", "electrician", 750, "gaon", "9876543214", 1),
    ("w6", "Kamlesh", "painter", 650, "chowk", "9876543215", 1),
    ("w7", "Dinesh", "mistri", 850, "mohalla", "9876543216", 1),
    ("w8", "Raju", "helper", 450, "bus", "9876543217", 1),
    ("w9", "Firoz", "tiles", 950, "station", "9876543218", 1),
    ("w10", "Bunty", "welder", 800, "bazar", "9876543219", 0),
]
SEED_JOBS = [
    ("j1", "mistri", 3, 850, "mohalla", "9876500001"),
    ("j2", "labour", 5, 550, "chowk", "9876500002"),
]


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize():
    with connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS workers (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, skill TEXT NOT NULL,
                rate INTEGER NOT NULL, area TEXT NOT NULL, phone TEXT NOT NULL,
                available INTEGER NOT NULL DEFAULT 1 CHECK(available IN (0,1))
            );
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, skill TEXT NOT NULL, count INTEGER NOT NULL,
                rate INTEGER NOT NULL, area TEXT NOT NULL, phone TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS requests (
                id TEXT PRIMARY KEY, workerId TEXT NOT NULL, workerName TEXT NOT NULL,
                skill TEXT NOT NULL, area TEXT NOT NULL, rate INTEGER NOT NULL,
                status TEXT NOT NULL, at INTEGER NOT NULL, jobId TEXT,
                workerPhone TEXT NOT NULL DEFAULT '', requesterName TEXT NOT NULL DEFAULT '',
                requesterPhone TEXT NOT NULL DEFAULT '', jobNotes TEXT NOT NULL DEFAULT ''
            );
        """)
        columns = {row["name"] for row in db.execute("PRAGMA table_info(requests)")}
        for column, definition in (("workerPhone", "TEXT NOT NULL DEFAULT ''"), ("requesterName", "TEXT NOT NULL DEFAULT ''"), ("requesterPhone", "TEXT NOT NULL DEFAULT ''"), ("jobNotes", "TEXT NOT NULL DEFAULT ''")):
            if column not in columns:
                db.execute(f"ALTER TABLE requests ADD COLUMN {column} {definition}")
        if db.execute("SELECT COUNT(*) FROM workers").fetchone()[0] == 0:
            db.executemany("INSERT INTO workers VALUES (?,?,?,?,?,?,?)", SEED_WORKERS)
        if db.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 0:
            db.executemany("INSERT INTO jobs VALUES (?,?,?,?,?,?)", SEED_JOBS)


class Handler(BaseHTTPRequestHandler):
    server_version = "Kaam/1.0"

    def send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/data":
            with connect() as db:
                workers = [dict(r) | {"available": bool(r["available"])} for r in db.execute("SELECT * FROM workers ORDER BY rowid")]
                jobs = [dict(r) for r in db.execute("SELECT * FROM jobs ORDER BY rowid DESC")]
                requests = [dict(r) for r in db.execute("SELECT * FROM requests ORDER BY at DESC")]
            return self.send_json({"workers": workers, "jobs": jobs, "requests": requests})
        if route == "/" or route == "/index.html":
            page = (ROOT / "index.html").read_text(encoding="utf-8-sig")
            if page.startswith("---"):
                page = page.split("---", 2)[-1]
            page = page.replace('<link rel="stylesheet" href="{{ \'/assets/css/style.css\' | relative_url }}">', "")
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        self.send_error(404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/sync":
            return self.send_error(404)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if size < 2 or size > 2_000_000:
                return self.send_json({"error": "Request size is invalid"}, 413)
            data = json.loads(self.rfile.read(size))
            workers = data.get("workers", [])
            jobs = data.get("jobs", [])
            requests = data.get("requests", [])
            if not all(isinstance(x, list) for x in (workers, jobs, requests)):
                return self.send_json({"error": "Expected worker, job, and request lists"}, 400)
            if max(map(len, (workers, jobs, requests))) > 5000:
                return self.send_json({"error": "Too many records"}, 413)
            with connect() as db:
                db.execute("DELETE FROM requests")
                db.execute("DELETE FROM jobs")
                db.execute("DELETE FROM workers")
                db.executemany("INSERT INTO workers(id,name,skill,rate,area,phone,available) VALUES(?,?,?,?,?,?,?)", [
                    (str(w["id"]), str(w["name"])[:100], str(w["skill"])[:40], int(w["rate"]), str(w["area"])[:40], str(w.get("phone", ""))[:30], int(bool(w.get("available", True)))) for w in workers
                ])
                db.executemany("INSERT INTO jobs(id,skill,count,rate,area,phone) VALUES(?,?,?,?,?,?)", [
                    (str(j["id"]), str(j["skill"])[:40], int(j["count"]), int(j["rate"]), str(j["area"])[:40], str(j.get("phone", ""))[:30]) for j in jobs
                ])
                db.executemany("INSERT INTO requests(id,workerId,workerName,skill,area,rate,status,at,jobId,workerPhone,requesterName,requesterPhone,jobNotes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", [
                    (str(r["id"]), str(r["workerId"]), str(r.get("workerName", ""))[:100], str(r["skill"])[:40], str(r["area"])[:40], int(r["rate"]), str(r.get("status", "pending"))[:20], int(r.get("at", 0)), str(r["jobId"]) if r.get("jobId") else None, str(r.get("workerPhone", ""))[:30], str(r.get("requesterName", ""))[:100], str(r.get("requesterPhone", ""))[:30], str(r.get("jobNotes", ""))[:500]) for r in requests
                ])
            return self.send_json({"ok": True})
        except (ValueError, TypeError, KeyError, json.JSONDecodeError, sqlite3.IntegrityError) as exc:
            return self.send_json({"error": "Invalid workforce data", "detail": str(exc)}, 400)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    initialize()
    host, port = "127.0.0.1", 8000
    print(f"Kaam is running at http://{host}:{port}")
    print(f"SQLite database: {DB}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()

