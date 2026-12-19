"""An atomic, append-only quota and first-response journal shared by every generation path."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import time
import os
from ..v1.common import digest, dumps, strict, require

CAPS = {"pilot": 600, "official": 5904, "check": 12}
TOTAL = 8000


def home():
    return Path(os.getenv("OPTOBENCH_V11_HOME", ".optobench-private/v11")).resolve()


class Journal:
    def __init__(self, root=None, readonly=False):
        self.root = Path(root or home())
        self.path = self.root / "requests.sqlite3"
        self.readonly = readonly
        if readonly:
            require(self.path.is_file(), "缺少 requests.sqlite3 原始首答账本")
            self.db = sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)
        else:
            self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.db = sqlite3.connect(self.path, timeout=10)
            self.path.chmod(0o600)
            self.db.executescript("""
            PRAGMA synchronous=FULL;
            CREATE TABLE IF NOT EXISTS intents(
              key TEXT PRIMARY KEY, phase TEXT, sent REAL, payload TEXT, binding TEXT);
            CREATE TABLE IF NOT EXISTS replies(
              key TEXT PRIMARY KEY REFERENCES intents(key), received REAL, body TEXT, binding TEXT);
            """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def counts(self):
        return dict(self.db.execute("SELECT phase,count(*) FROM intents GROUP BY phase"))

    def rows(self, phase):
        return self.db.execute(
            """SELECT i.key,i.sent,i.binding,r.received,r.binding FROM intents i
                                 LEFT JOIN replies r USING(key) WHERE phase=? ORDER BY i.rowid""",
            (phase,),
        ).fetchall()

    def exchange(self, phase, key, req, send=None):
        require(phase in CAPS, "phase")

        def reserve():
            row = self.db.execute(
                "SELECT phase,sent,payload,binding FROM intents WHERE key=?", (key,)
            ).fetchone()
            if row:
                scope, ts, payload, h = row
                require(
                    scope == phase and payload == dumps(req) and h == digest([key, phase, ts, req]),
                    "请求或时间绑定变化",
                )
                return False, h
            require(not self.readonly and send is not None, "缺少请求意图")
            totals = self.counts()
            require(
                sum(totals.values()) < TOTAL and totals.get(phase, 0) < CAPS[phase], "生成预算耗尽"
            )
            ts = time.time()
            h = digest([key, phase, ts, req])
            self.db.execute(
                "INSERT INTO intents VALUES (?,?,?,?,?)", (key, phase, ts, dumps(req), h)
            )
            return True, h

        if self.readonly:
            new, h = reserve()
        else:
            with self.transaction():
                new, h = reserve()
        if new:
            result = send(req)
            ts = time.time()
            with self.transaction():
                self.db.execute(
                    "INSERT INTO replies VALUES (?,?,?,?)",
                    (key, ts, dumps(result), digest([h, ts, result])),
                )
        row = self.db.execute(
            "SELECT received,body,binding FROM replies WHERE key=?", (key,)
        ).fetchone()
        if not row:
            return dict(status="send_unknown", raw="", seconds=0.0), h, None
        ts, raw, rh = row
        result = strict(raw)
        require(rh == digest([h, ts, result]), "原始回复或时间绑定变化")
        return result, h, rh
