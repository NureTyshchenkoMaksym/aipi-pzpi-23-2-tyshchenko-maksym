"""Local run records with nullable quality/usage; no secrets intentionally logged."""
import contextlib
import csv
import io
import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

def safe_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value

class Journal:
    def __init__(self, path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runs(
               id TEXT PRIMARY KEY, timestamp TEXT NOT NULL, session TEXT NOT NULL,
               kind TEXT NOT NULL, mode TEXT NOT NULL, request TEXT NOT NULL,
               llm_calls INTEGER, fixture_calls INTEGER, embedding_calls INTEGER,
               tokens INTEGER, seconds REAL, status TEXT, sources INTEGER,
               helpful INTEGER CHECK(helpful IN (0,1)), saved_note TEXT)""")

    @contextlib.contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def append(self, session, kind, mode, request, **metrics):
        run_id = uuid4().hex
        with self.connect() as db:
            db.execute("""INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (run_id, datetime.now(timezone.utc).isoformat(), session, kind, mode,
                        request, metrics.get("llm_calls"), metrics.get("fixture_calls"),
                        metrics.get("embedding_calls"), metrics.get("tokens"), metrics.get("seconds"),
                        metrics.get("status"), metrics.get("sources"), None, None))
        return run_id

    def rows(self):
        with self.connect() as db:
            return [dict(row) for row in db.execute("SELECT * FROM runs ORDER BY timestamp DESC")]

    def rate(self, run_id, helpful):
        if type(helpful) is not bool:
            raise ValueError("Оцінка має бути логічною.")
        with self.connect() as db:
            if not db.execute("UPDATE runs SET helpful=? WHERE id=?", (int(helpful),run_id)).rowcount:
                raise ValueError("Невідомий запуск.")

    def mark_saved(self, run_id, note):
        with self.connect() as db:
            db.execute("UPDATE runs SET saved_note=? WHERE id=?", (note, run_id))

    def csv_bytes(self):
        rows = self.rows()
        output = io.StringIO()
        fields = ["id","timestamp","session","kind","mode","request","llm_calls","fixture_calls",
                  "embedding_calls","tokens","seconds","status","sources","helpful","saved_note"]
        w = csv.DictWriter(output, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow({k:safe_cell(v) for k,v in row.items()})
        return output.getvalue().encode("utf-8-sig")
