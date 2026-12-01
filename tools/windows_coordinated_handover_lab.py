"""Unprivileged disposable coordinator lab, NOT a production installer.
Fixed non-executable fixture bytes, simulated runtime state, no SCM or IPC.
SQLite FULL-sync journal and separate exclusive database writer lock.
"""
from contextlib import contextmanager
from dataclasses import asdict
import json
import secrets
import hashlib
import os
from pathlib import Path
import sqlite3
import stat

from tools.windows_coordinated_handover_contract import (
    Authority, Image, Pair, Phase, Rejected, Transaction,
)

NAMES = ("app.fixture", "native.fixture", "runtime.fixture")
OLD = (b"APL lab old app", b"APL lab old native", b"11")
NEW = (b"APL lab new app", b"APL lab new native", b"11")
MAGIC = b"APL disposable coordinator lab v1"

def image(commit, data):
    return Image(commit*40, hashlib.sha256(data).hexdigest())

PREVIOUS = Pair(image("1", OLD[0]), image("1", OLD[1]), True, True)
CANDIDATE = Pair(image("2", NEW[0]), image("2", NEW[1]), True, True)
STAGE = Pair(PREVIOUS.app, CANDIDATE.native, False, True)
OBSERVED = {"native_applied": STAGE, "application_verified": CANDIDATE,
            "commit": CANDIDATE, "rollback_verified": PREVIOUS, "abort": None}
PHASES = {"native_applied": Phase.NATIVE_APPLIED,
          "application_verified": Phase.APPLICATION_VERIFIED,
          "commit": Phase.COMMITTED, "rollback_verified": Phase.PREVIOUS_VERIFIED,
          "abort": Phase.ROLLBACK_PENDING}

def observation_json(pair):
    return json.dumps(None if pair is None else asdict(pair),sort_keys=True,separators=(",",":"))

def plain(path):
    if path.is_symlink() or (path.exists() and
            getattr(path.stat(follow_symlinks=False), "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise Rejected("reparse fixture path")
    return path

class Lab:
    def __init__(self, root):
        self.root = plain(Path(root))
        if not self.root.is_dir() or self._path("LAB").read_bytes() != MAGIC:
            raise Rejected("not a disposable lab")
        self._lock = None

    @classmethod
    def create(cls, root):
        root = plain(Path(root))
        if not root.is_dir() or any(root.iterdir()):
            raise Rejected("lab requires empty disposable directory")
        with (root/"LAB").open("xb") as f:
            f.write(MAGIC)
        obj = cls(root)
        with obj.exclusive():
            for name, data in zip(NAMES, OLD):
                obj._write(name, data)
            with obj._db() as db:
                db.execute("CREATE TABLE authority (session TEXT NOT NULL, nonce TEXT NOT NULL)")
                db.execute("INSERT INTO authority VALUES (?,?)",(secrets.token_hex(16),secrets.token_hex(32)))
                db.execute("CREATE TABLE events (seq INTEGER PRIMARY KEY, event TEXT NOT NULL, tick INTEGER NOT NULL, session TEXT NOT NULL, observation TEXT NOT NULL)")
                db.execute("CREATE TABLE backup (name TEXT PRIMARY KEY, data BLOB NOT NULL)")
                db.executemany("INSERT INTO backup VALUES (?,?)", zip(NAMES, OLD))
                session = db.execute("SELECT session FROM authority").fetchone()[0]
                db.execute("INSERT INTO events VALUES (0,'prepared',0,?,?)",(session,observation_json(PREVIOUS)))
                db.execute("CREATE TABLE admission (started INTEGER NOT NULL CHECK(started IN (0,1)))")
                db.execute("INSERT INTO admission VALUES (0)")
        return obj

    def _path(self, name):
        p = plain(self.root / name)
        if p.exists() and not p.is_file():
            raise Rejected("unexpected fixture path")
        return p

    @contextmanager
    def _db(self):
        self._require_lock()
        db = sqlite3.connect(self._path("journal.db"), timeout=0)
        try:
            db.execute("PRAGMA synchronous=FULL")
            with db:
                yield db
        finally:
            db.close()

    @contextmanager
    def exclusive(self):
        if self._lock is not None:
            raise Rejected("recursive lock")
        db = sqlite3.connect(self._path("lock.db"), timeout=0)
        try:
            db.execute("BEGIN IMMEDIATE")
            self._lock = db
            yield
        finally:
            self._lock = None
            db.close()

    def _require_lock(self):
        if self._lock is None:
            raise Rejected("exclusive lock required")

    def _write(self, name, data):
        self._require_lock()
        if name not in NAMES:
            raise Rejected("unknown fixture")
        path, tmp = self._path(name), self._path(name+".tmp")
        with tmp.open("xb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
        if path.read_bytes() != data:
            raise Rejected("write readback mismatch")

    def observe(self):
        self._require_lock()
        app, native, flags = (self._path(n).read_bytes() for n in NAMES)
        if flags not in (b"00", b"01", b"10", b"11"):
            raise Rejected("unknown runtime flags")
        def identity(data, i, previous, candidate):
            if data == OLD[i]: return previous
            if data == NEW[i]: return candidate
            raise Rejected("unknown fixture bytes")
        return Pair(identity(app,0,PREVIOUS.app,CANDIDATE.app),
                    identity(native,1,PREVIOUS.native,CANDIDATE.native),
                    flags[:1] == b"1", flags[1:] == b"1")

    def state(self):
        with self._db() as db:
            authorities = db.execute("SELECT session,nonce FROM authority LIMIT 2").fetchall()
            rows = db.execute("SELECT seq,event,tick,session,observation FROM events ORDER BY seq LIMIT 7").fetchall()
        if len(authorities) != 1:
            raise Rejected("invalid lab authority")
        authority = Authority(authorities[0][0],101,10001,authorities[0][1])
        if not rows or rows[0] != (0,"prepared",0,authority.session,observation_json(PREVIOUS)) or len(rows)>6:
            raise Rejected("invalid journal")
        tx = Transaction.prepare(authority,PREVIOUS,CANDIDATE,0,120,
                                 package_trusted=True,protected_boundary=True,
                                 predecessor_verified=True,previous_trusted=True)
        for i,(seq,event,tick,session,observation) in enumerate(rows[1:],1):
            if (seq != i or event not in PHASES or session != authority.session
                    or observation != observation_json(OBSERVED[event])):
                raise Rejected("invalid journal event or observation")
            tx = tx.advance(event,authority,tick,observed=OBSERVED[event],evidence_verified=True)
            if tx.phase != PHASES[event]:
                raise Rejected("invalid recorded transition")
        return tx

    def _record(self,event,tick,observed=None,*,process_evidence=None):
        current = self.state()
        nxt = current.advance(event,current.authority,tick,observed=observed,evidence_verified=True)
        if nxt.phase != PHASES[event]:
            raise Rejected("transition mismatch")
        with self._db() as db:
            seq = db.execute("SELECT MAX(seq)+1 FROM events").fetchone()[0]
            db.execute("INSERT INTO events VALUES (?,?,?,?,?)",
                       (seq,event,tick,current.authority.session,observation_json(observed)))
            if process_evidence is not None:
                db.execute("INSERT INTO process_observations VALUES (?,?)",
                           (event,json.dumps(process_evidence,sort_keys=True)))
        return nxt

    def _backup(self):
        with self._db() as db:
            rows = dict(db.execute("SELECT name,data FROM backup"))
        if rows != dict(zip(NAMES,OLD)):
            raise Rejected("missing or changed backup")
        return rows
    def apply(self, fault=lambda point: None):
        """Admit once; an interrupted transaction requires explicit recovery."""
        with self.exclusive():
            if self.state().phase != Phase.PREPARED or self.observe() != PREVIOUS:
                raise Rejected("unresolved transaction")
            self._backup()
            with self._db() as db:
                if db.execute("SELECT started FROM admission").fetchall() != [(0,)]:
                    raise Rejected("already admitted")
                db.execute("UPDATE admission SET started=1")
            fault("after_admission")
            self._write("runtime.fixture",b"00")
            fault("after_stop")
            self._write("native.fixture",NEW[1])
            self._write("runtime.fixture",b"01")
            fault("native_before_receipt")
            self._record("native_applied",1,self.observe())
            fault("native_after_receipt")
            self._write("app.fixture",NEW[0])
            fault("application_before_start")
            self._write("runtime.fixture",b"11")
            fault("application_before_receipt")
            self._record("application_verified",2,self.observe())
            fault("application_after_receipt")
            self._record("commit",3,self.observe())
            fault("commit_before_cleanup")
            self._cleanup()
            fault("commit_after_cleanup")

    def recover(self,fault=lambda point: None):
        """Explicit reconciliation of an isolated fixture, never live software."""
        with self.exclusive():
            tx = self.state()
            if tx.may_discard_backup:
                self._cleanup()
                return tx.phase
            rows = self._backup()
            self.observe()
            # A staging artifact is ambiguous; preserve everything for review.
            if any(self._path(n+".tmp").exists() for n in NAMES):
                raise Rejected("unresolved fixture staging")
            if tx.phase != Phase.ROLLBACK_PENDING:
                self._record("abort",tx.last_observation+1)
            fault("rollback_before_restore")
            self._write("runtime.fixture",b"00")
            self._write("native.fixture",rows[NAMES[1]])
            fault("rollback_native_restored")
            self._write("app.fixture",rows[NAMES[0]])
            self._write("runtime.fixture",rows[NAMES[2]])
            fault("rollback_before_receipt")
            self._record("rollback_verified",self.state().last_observation+1,self.observe())
            fault("rollback_after_receipt")
            self._cleanup()
            return Phase.PREVIOUS_VERIFIED

    def _cleanup(self):
        tx = self.state()
        if not tx.may_discard_backup:
            raise Rejected("backup retention required")
        expected = CANDIDATE if tx.phase == Phase.COMMITTED else PREVIOUS
        if self.observe() != expected or any(self._path(n+".tmp").exists() for n in NAMES):
            raise Rejected("terminal readback mismatch")
        with self._db() as db:
            db.execute("DELETE FROM backup")

    def backup_count(self):
        with self._db() as db:
            return db.execute("SELECT COUNT(*) FROM backup").fetchone()[0]
