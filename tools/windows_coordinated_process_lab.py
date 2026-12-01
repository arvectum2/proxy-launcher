"""Real subprocess and private inherited-pipe lab. No privileged operations.

Only the fixed non-executable Lab fixture can be used. This is NOT the
production coordinator or a cross-privilege authentication mechanism.
"""
import hashlib
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import hmac

from tools.windows_coordinated_handover_contract import Phase, Rejected
from tools.windows_coordinated_handover_lab import (
    Lab, NAMES, OLD, NEW, PREVIOUS, CANDIDATE, STAGE,
)

def fixture_python():
    # Windows venv python.exe is a redirector. The process handle obtained
    # by Popen belongs to it, not to the interpreter reporting readiness.
    # The lab uses only stdlib, so bind the actual base interpreter directly.
    return sys._base_executable if os.name == "nt" else sys.executable


MAX_FRAME = 1024
WORKER = """import sys,os,hashlib,json
with open(sys.argv[1],'rb') as f: data=f.read(1024)
print(json.dumps(dict(pid=os.getpid(),sha256=hashlib.sha256(data).hexdigest())),flush=True)
sys.stdin.buffer.read()
"""

class Frames:
    def __init__(self, stream):
        self.q = queue.Queue(maxsize=1)
        def read():
            # Raw descriptor read avoids a buffered-reader lock at interpreter
            # shutdown when the owner keeps its pipe open.
            pending = b""
            try:
                while True:
                    block = os.read(stream.fileno(),MAX_FRAME+1)
                    if not block:
                        self.q.put(None)
                        return
                    pending += block
                    while b"\n" in pending:
                        line,pending = pending.split(b"\n",1)
                        if len(line)+1>MAX_FRAME:
                            self.q.put(None)
                            return
                        self.q.put(line)
                    if len(pending)>=MAX_FRAME:
                        self.q.put(None)
                        return
            except (OSError,ValueError):
                self.q.put(None)
        threading.Thread(target=read,daemon=True).start()

    def next(self, deadline):
        try:
            line = self.q.get(timeout=max(0,deadline-time.monotonic()))
        except queue.Empty:
            raise Rejected("pipe deadline")
        if line is None:
            raise EOFError("private pipe closed or oversized")
        def unique(pairs):
            result={}
            for key,value in pairs:
                if key in result:
                    raise Rejected("duplicate frame key")
                result[key]=value
            return result
        try:
            data=json.loads(line,object_pairs_hook=unique)
        except (UnicodeError,ValueError,RecursionError) as exc:
            raise Rejected("invalid frame") from exc
        if not isinstance(data,dict):
            raise Rejected("not an object")
        return data

def emit(stream, data):
    raw=(json.dumps(data,separators=(",",":"))+"\n").encode("ascii")
    if len(raw)>MAX_FRAME: raise Rejected("oversized response")
    stream.write(raw)
    stream.flush()

def creation(process):
    # The retained handle, not a lookup by a reusable PID.
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes
    get=ctypes.WinDLL("kernel32",use_last_error=True).GetProcessTimes
    get.argtypes=[wintypes.HANDLE]+[ctypes.POINTER(wintypes.FILETIME)]*4
    get.restype=wintypes.BOOL
    stamps=[wintypes.FILETIME() for _ in range(4)]
    if not get(wintypes.HANDLE(int(process._handle)),*(ctypes.byref(x) for x in stamps)):
        raise OSError(ctypes.get_last_error(),"GetProcessTimes")
    return (stamps[0].dwHighDateTime<<32)|stamps[0].dwLowDateTime

class ProcessPair:
    def __init__(self, lab):
        self.lab=lab
        self.workers={}

    def start(self, role):
        if role in self.workers: raise Rejected("already running")
        name=NAMES[role]
        path=self.lab._path(name)
        data=path.read_bytes()
        if data not in (OLD[role],NEW[role]):
            raise Rejected("unknown fixture bytes")
        child=subprocess.Popen([fixture_python(),"-I","-S","-u","-c",WORKER,str(path)],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                               close_fds=True)
        self.workers[role]=(child,None,None)
        try:
            frame=Frames(child.stdout).next(time.monotonic()+5)
            digest=hashlib.sha256(data).hexdigest()
            if frame!={"pid":child.pid,"sha256":digest} or child.poll() is not None:
                raise Rejected("worker readiness mismatch")
            self.workers[role]=(child,digest,creation(child))
        except BaseException:
            self.stop(role)
            raise

    def stop(self, role):
        record=self.workers.pop(role,None)
        if record is None: return
        child,_,_=record
        try:
            if child.stdin: child.stdin.close()
            try: child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()  # only this retained fixture child handle
                child.wait(timeout=3)
        finally:
            if child.stdout: child.stdout.close()

    def close(self):
        for role in tuple(self.workers): self.stop(role)

    def observe(self):
        pair=self.lab.observe()
        expected=(pair.app_running,pair.native_running)
        evidence=[]
        for role in (0,1):
            record=self.workers.get(role)
            if record is None:
                if expected[role]: raise Rejected("missing real fixture process")
                continue
            child,digest,stamp=record
            if child.poll() is not None or not expected[role]:
                raise Rejected("fixture process state mismatch")
            if digest!=hashlib.sha256(self.lab._path(NAMES[role]).read_bytes()).hexdigest() or creation(child)!=stamp:
                raise Rejected("fixture process identity drift")
            evidence.append({"role":role,"pid":child.pid,"created":stamp,"sha256":digest})
        return pair,evidence

    def set_state(self, flags):
        self.lab._write(NAMES[2],flags)

    def native(self):
        self.stop(0)
        self.stop(1)
        self.set_state(b"00")
        self.lab._write(NAMES[1],NEW[1])
        self.start(1)
        self.set_state(b"01")

    def application(self):
        self.lab._write(NAMES[0],NEW[0])
        self.start(0)
        self.set_state(b"11")

    def rollback(self):
        rows=self.lab._backup()
        self.close()
        self.set_state(b"00")
        self.lab._write(NAMES[1],rows[NAMES[1]])
        self.lab._write(NAMES[0],rows[NAMES[0]])
        self.start(1)
        self.start(0)
        self.set_state(b"11")

def serve(root, deadline_seconds=12):
    lab=Lab(root)
    pair=ProcessPair(lab)
    incoming=Frames(sys.stdin.buffer)
    out=sys.stdout.buffer
    deadline=time.monotonic()+deadline_seconds
    with lab.exclusive():
        if lab.state().phase!=Phase.PREPARED or lab.observe()!=PREVIOUS:
            raise Rejected("fresh fixture required")
        lab._backup()
        with lab._db() as db:
            if db.execute("SELECT started FROM admission").fetchall()!=[(0,)]:
                raise Rejected("already admitted")
            db.execute("UPDATE admission SET started=1")
            db.execute("CREATE TABLE process_observations(event TEXT PRIMARY KEY, evidence TEXT NOT NULL)")
        authority=lab.state().authority
        seq=1

        def record(event,tick):
            if event != "rollback_verified" and time.monotonic()>=deadline:
                raise Rejected("phase deadline")
            observed,evidence=pair.observe()
            # Phase and actual handle evidence commit in one SQLite transaction.
            if event != "rollback_verified" and time.monotonic()>=deadline:
                raise Rejected("phase deadline")
            lab._record(event,tick,observed,process_evidence=evidence)

        def rollback():
            tx=lab.state()
            if tx.may_discard_backup:
                return tx.phase.value
            if tx.phase!=Phase.ROLLBACK_PENDING:
                lab._record("abort",tx.last_observation+1)
            pair.rollback()
            record("rollback_verified",lab.state().last_observation+1)
            if pair.observe()[0]!=PREVIOUS:
                raise Rejected("previous process pair drift")
            lab._cleanup()
            return Phase.PREVIOUS_VERIFIED.value

        try:
            pair.start(1)
            pair.start(0)
            pair.observe()
            emit(out,{"session":authority.session,"nonce":authority.nonce,"phase":"prepared"})
            while True:
                try:
                    frame=incoming.next(deadline)
                except (EOFError,Rejected):
                    rollback()
                    return
                if (set(frame)!={"session","nonce","seq","command"}
                    or not isinstance(frame["session"],str)
                    or not isinstance(frame["nonce"],str)
                    or not frame["session"].isascii() or not frame["nonce"].isascii()
                    or not hmac.compare_digest(frame["session"],authority.session)
                    or not hmac.compare_digest(frame["nonce"],authority.nonce)
                    or type(frame["seq"]) is not int or frame["seq"]!=seq):
                    rollback()
                    return
                seq+=1
                command=frame["command"]
                phase=lab.state().phase
                if time.monotonic()>=deadline or command=="abort":
                    status=rollback()
                    emit(out,{"phase":status})
                    return
                if command=="native" and phase==Phase.PREPARED:
                    pair.native()
                    record("native_applied",1)
                elif command=="application" and phase==Phase.NATIVE_APPLIED:
                    pair.application()
                    record("application_verified",2)
                elif command=="commit" and phase==Phase.APPLICATION_VERIFIED:
                    # Re-observe after application acknowledgement, before commit.
                    record("commit",3)
                    if pair.observe()[0]!=CANDIDATE:
                        raise Rejected("candidate process pair drift")
                    lab._cleanup()
                    emit(out,{"phase":"committed"})
                    return
                else:
                    rollback()
                    return
                emit(out,{"phase":lab.state().phase.value})
        except (OSError,Rejected,EOFError):
            # A lost reply before commit must not be interpreted as commit.
            # Once terminal, never replay or change the decision.
            rollback()
            return
        finally:
            pair.close()

if __name__=="__main__":
    if len(sys.argv)!=2: raise SystemExit("isolated lab root required")
    serve(Path(sys.argv[1]))
