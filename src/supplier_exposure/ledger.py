"""Durable run ledger: resumable steps, a human review queue, and a hash-chained audit trail.
SQLite, standard library. Re-running a pipeline skips steps already recorded."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS step (vendor_id TEXT, step TEXT, status TEXT, payload TEXT, ts REAL,
  PRIMARY KEY (vendor_id, step));
CREATE TABLE IF NOT EXISTS decision (vendor_id TEXT PRIMARY KEY, payload TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS review (vendor_id TEXT PRIMARY KEY, reason TEXT, status TEXT,
  resolution TEXT, resolved_by TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS override_history (seq INTEGER PRIMARY KEY AUTOINCREMENT, vendor_id TEXT,
  resolution TEXT, by TEXT, ts REAL, active INTEGER);
CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, actor TEXT,
  action TEXT, payload TEXT, prev_hash TEXT, hash TEXT);
"""


class Ledger:
    def __init__(self, path="runs/ledger.db"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)

    # ---- steps (resume) -------------------------------------------
    def done(self, vendor_id, step, max_age_s=None, now=None):
        """Recorded result of a step, or None. With max_age_s, a result older than the freshness
        policy counts as not done, so the step is re-verified."""
        row = self.db.execute("SELECT payload, ts FROM step WHERE vendor_id=? AND step=? AND status='ok'",
                              (vendor_id, step)).fetchone()
        if not row:
            return None
        if max_age_s is not None and (time.time() if now is None else now) - row[1] >= max_age_s:
            return None
        return json.loads(row[0])

    def record(self, vendor_id, step, payload, status="ok"):
        self.db.execute("INSERT OR REPLACE INTO step VALUES (?,?,?,?,?)",
                        (vendor_id, step, status, json.dumps(payload, sort_keys=True), time.time()))
        self.db.commit()

    # ---- decisions and review queue ---------------------------------
    def save_decision(self, vendor_id, decision):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO decision VALUES (?,?,?)",
                            (vendor_id, json.dumps(decision, sort_keys=True), time.time()))
            self.audit("pipeline", "decision", {"vendor_id": vendor_id, "parent": decision.get("parent"),
                                                "grade": decision.get("grade"), "path": decision.get("path")})
            # Keep an analyst's active resolution. Refresh the reason or retire a pending review on resume.
            if decision.get("needs_review"):
                self.db.execute("INSERT INTO review VALUES (?,?,?,?,?,?) ON CONFLICT(vendor_id) DO UPDATE "
                                "SET reason=excluded.reason, status='open', ts=excluded.ts WHERE status!='resolved'",
                                (vendor_id, decision.get("review_reason"), "open", None, None, time.time()))
            else:
                self.db.execute("UPDATE review SET status='closed', ts=? WHERE vendor_id=? AND status='open'",
                                (time.time(), vendor_id))

    def decisions(self):
        out = {}
        for vid, payload in self.db.execute("SELECT vendor_id, payload FROM decision"):
            d = json.loads(payload)
            r = self.db.execute("SELECT status, resolution, resolved_by FROM review WHERE vendor_id=?", (vid,)).fetchone()
            if r and r[0] == "resolved":
                d = {**d, "override": json.loads(r[1]), "resolved_by": r[2]}
            out[vid] = d
        return out

    def open_reviews(self):
        return self.db.execute("SELECT vendor_id, reason FROM review WHERE status='open' ORDER BY vendor_id").fetchall()

    def resolve(self, vendor_id, parent, note, by):
        self._override(vendor_id, parent, note, by, "open")

    def override_again(self, vendor_id, parent, note, by):
        """A later manual override of an already-resolved vendor."""
        self._override(vendor_id, parent, note, by, "resolved")

    def _override(self, vendor_id, parent, note, by, expected):
        res = {"parent": parent, "note": note}
        with self.db:
            n = self.db.execute("UPDATE review SET status='resolved', resolution=?, resolved_by=?, ts=? "
                                "WHERE vendor_id=? AND status=?",
                                (json.dumps(res), by, time.time(), vendor_id, expected)).rowcount
            if not n:
                raise KeyError(f"no {expected} review for {vendor_id}")
            self.db.execute("UPDATE override_history SET active=0 WHERE vendor_id=? AND active=1", (vendor_id,))
            self.db.execute("INSERT INTO override_history (vendor_id, resolution, by, ts, active) VALUES (?,?,?,?,1)",
                            (vendor_id, json.dumps(res), by, time.time()))
            self.audit(by, "override", {"vendor_id": vendor_id, **res})

    def rollback(self, vendor_id, by, reason):
        """Restore the previous analyst and resolution or return to the latest pipeline decision."""
        with self.db:
            # 1 = current, 0 = restorable, -1 = rolled back. A later edit must not revive a rejected override.
            n = self.db.execute("UPDATE override_history SET active=-1 WHERE vendor_id=? AND active=1",
                                (vendor_id,)).rowcount
            if not n:
                raise KeyError(f"no active override for {vendor_id}")
            prev = self.db.execute("SELECT seq, resolution, by FROM override_history WHERE vendor_id=? "
                                   "AND active=0 ORDER BY seq DESC LIMIT 1", (vendor_id,)).fetchone()
            if prev:
                self.db.execute("UPDATE override_history SET active=1 WHERE seq=?", (prev[0],))
                self.db.execute("UPDATE review SET resolution=?, resolved_by=?, ts=? WHERE vendor_id=?",
                                (prev[1], prev[2], time.time(), vendor_id))
                restored = json.loads(prev[1])
            else:
                payload = self.db.execute("SELECT payload FROM decision WHERE vendor_id=?", (vendor_id,)).fetchone()[0]
                decision = json.loads(payload)
                status = "open" if decision.get("needs_review") else "closed"
                self.db.execute("UPDATE review SET status=?, reason=?, resolution=NULL, resolved_by=NULL, ts=? "
                                "WHERE vendor_id=?", (status, decision.get("review_reason"), time.time(), vendor_id))
                restored = None
            self.audit(by, "rollback", {"vendor_id": vendor_id, "reason": reason, "restored": restored})

    # ---- hash-chained audit ----------------------------------------
    def audit(self, actor, action, payload):
        prev = self.db.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
        prev = prev[0] if prev else "0" * 64
        ts = round(time.time(), 3)
        body = json.dumps({"ts": ts, "actor": actor, "action": action, "payload": payload}, sort_keys=True)
        h = hashlib.sha256((prev + body).encode()).hexdigest()
        self.db.execute("INSERT INTO audit (ts, actor, action, payload, prev_hash, hash) VALUES (?,?,?,?,?,?)",
                        (ts, actor, action, json.dumps(payload, sort_keys=True), prev, h))

    def verify_audit(self):
        prev = "0" * 64
        for seq, ts, actor, action, payload, p, h in self.db.execute("SELECT * FROM audit ORDER BY seq"):
            body = json.dumps({"ts": ts, "actor": actor, "action": action, "payload": json.loads(payload)}, sort_keys=True)
            if p != prev or hashlib.sha256((prev + body).encode()).hexdigest() != h:
                return False, seq
            prev = h
        return True, None
