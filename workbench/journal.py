import csv
import io
import json
import sqlite3
from contextlib import closing

COLS = ["id", "created", "kind", "request", "seconds", "llm_calls", "status", "rating", "steps"]


class Journal:
    def __init__(self, path="workbench.db"):
        self.path = str(path)
        self._sql("CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY,"
                  "created TEXT DEFAULT CURRENT_TIMESTAMP,kind TEXT,request TEXT,"
                  "seconds REAL,llm_calls INT,status TEXT,rating INT,steps TEXT)")

    def _sql(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute(sql, args)
            return cur.fetchall() if cur.description else cur.lastrowid

    def add(self, kind, request, seconds, llm_calls, status, steps=()):
        return self._sql(
            "INSERT INTO runs(kind,request,seconds,llm_calls,status,steps) VALUES(?,?,?,?,?,?)",
            (kind, request[:200], round(seconds, 2), llm_calls, status, json.dumps(list(steps))))

    def rate(self, run_id, rating):
        self._sql("UPDATE runs SET rating=? WHERE id=?", (rating, run_id))

    def rows(self):
        return [dict(zip(COLS, r)) for r in self._sql("SELECT * FROM runs ORDER BY id DESC")]

    def csv(self):
        out = io.StringIO()
        writer = csv.DictWriter(out, COLS)
        writer.writeheader()
        writer.writerows(self.rows())
        return out.getvalue()
