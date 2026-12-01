"""Private-pipe/real worker acceptance in disposable directories."""
import json
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

from tools.windows_coordinated_handover_contract import Phase, Rejected
from tools.windows_coordinated_handover_lab import Lab, PREVIOUS, CANDIDATE
from tools.windows_coordinated_process_lab import Frames, ProcessPair, emit, fixture_python

ROOT=Path(__file__).resolve().parents[1]
COMMAND=[fixture_python(),"-B","-m","tools.windows_coordinated_process_lab"]

class ProcessLabTests(unittest.TestCase):
    @contextmanager
    def start(self,td,command=None):
        Lab.create(td)
        p=subprocess.Popen((command or COMMAND)+[td],cwd=ROOT,stdin=subprocess.PIPE,
                           stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True)
        try:
            reader=Frames(p.stdout)
            hello=reader.next(time.monotonic()+8)
            self.assertEqual(hello["phase"],"prepared")
            yield p,reader,hello
        finally:
            self.finish(p)

    def finish(self,p):
        if p.stdin and not p.stdin.closed: p.stdin.close()
        try: p.wait(timeout=18)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait(timeout=5)
        if p.stdout: p.stdout.close()

    def send(self,p,h,sequence,command,**changes):
        frame={"session":h["session"],"nonce":h["nonce"],"seq":sequence,"command":command}
        frame.update(changes)
        emit(p.stdin,frame)

    def check(self,td,phase,pair,events):
        lab=Lab(td)
        with lab.exclusive():
            self.assertEqual(lab.state().phase,phase)
            self.assertEqual(lab.observe(),pair)
            self.assertEqual(lab.backup_count(),0)
            with lab._db() as db:
                rows=db.execute("SELECT event,evidence FROM process_observations ORDER BY rowid").fetchall()
            self.assertEqual([x[0] for x in rows],events)
            for name,raw in rows:
                evidence=json.loads(raw)
                self.assertEqual(len(evidence),1 if name=="native_applied" else 2)
                self.assertEqual(len({x["pid"] for x in evidence}),len(evidence))
                if sys.platform=="win32":
                    self.assertTrue(all(isinstance(x["created"],int) and x["created"]>0 for x in evidence))
                expected=PREVIOUS if name=="rollback_verified" else CANDIDATE
                for item in evidence:
                    self.assertEqual(item["sha256"],(expected.app if item["role"]==0 else expected.native).sha256)

    def normal_steps(self,p,reader,h,count):
        for i,(command,phase) in enumerate((("native","native_applied"),
                                           ("application","application_verified"),
                                           ("commit","committed"))[:count],1):
            self.send(p,h,i,command)
            self.assertEqual(reader.next(time.monotonic()+8),{"phase":phase})

    def test_real_process_handover(self):
        with tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
            with self.start(td) as (p,r,h):
                self.normal_steps(p,r,h,3)
                self.assertEqual(p.wait(timeout=8),0)
                self.finish(p)
                self.check(td,Phase.COMMITTED,CANDIDATE,["native_applied","application_verified","commit"])

    def test_owner_disconnect_at_every_nonterminal_phase(self):
        for count in (0,1,2):
            with self.subTest(count=count),tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
                with self.start(td) as (p,r,h):
                    self.normal_steps(p,r,h,count)
                    p.stdin.close()
                    self.assertEqual(p.wait(timeout=12),0)
                    self.finish(p)
                    self.check(td,Phase.PREVIOUS_VERIFIED,PREVIOUS,
                               ["native_applied","application_verified"][:count]+["rollback_verified"])

    def test_lost_commit_reply_does_not_replay(self):
        with tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
            with self.start(td) as (p,r,h):
                self.normal_steps(p,r,h,2)
                self.send(p,h,3,"commit")
                # The owner does not consume the response; inspect the terminal receipt.
                p.stdin.close()
                self.assertEqual(p.wait(timeout=12),0)
                self.finish(p)
                self.check(td,Phase.COMMITTED,CANDIDATE,["native_applied","application_verified","commit"])

    def test_foreign_nonce_replay_and_malformed_frames(self):
        for kind in ("nonce","session","seq","unknown","oversize"):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
                with self.start(td) as (p,r,h):
                    if kind=="oversize":
                        p.stdin.write(b"x"*1025+b"\n")
                        p.stdin.flush()
                    elif kind=="unknown":
                        self.send(p,h,1,"not-a-command")
                    else:
                        self.send(p,h,1,"native",**{kind:9 if kind=="seq" else "f"*64})
                    self.assertEqual(p.wait(timeout=12),0)
                    self.finish(p)
                    self.check(td,Phase.PREVIOUS_VERIFIED,PREVIOUS,["rollback_verified"])

    def test_actual_owner_process_death(self):
        with tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
            Lab.create(td)
            owner=r"""
import os,sys,subprocess,time
from tools.windows_coordinated_process_lab import Frames,emit,fixture_python
p=subprocess.Popen([fixture_python(),"-B","-m","tools.windows_coordinated_process_lab",sys.argv[1]],
    stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,close_fds=True)
r=Frames(p.stdout)
h=r.next(time.monotonic()+8)
emit(p.stdin,dict(session=h["session"],nonce=h["nonce"],seq=1,command="native"))
assert r.next(time.monotonic()+8)["phase"]=="native_applied"
os._exit(83)
"""
            result=subprocess.run([fixture_python(),"-B","-c",owner,td],cwd=ROOT,
                                  capture_output=True,timeout=15)
            self.assertEqual(result.returncode,83,result.stderr)
            end=time.monotonic()+12
            while True:
                try:
                    self.check(td,Phase.PREVIOUS_VERIFIED,PREVIOUS,["native_applied","rollback_verified"])
                    break
                except sqlite3.OperationalError as exc:
                    if "locked" not in str(exc) or time.monotonic()>=end: raise
                    time.sleep(.15)

    @unittest.skipUnless(sys.platform=="win32","Windows venv redirector")
    def test_windows_venv_retains_actual_interpreter_identity(self):
        with tempfile.TemporaryDirectory(prefix="apl-process-venv-") as td:
            venv=Path(td)/"venv"
            result=subprocess.run([fixture_python(),"-m","venv","--without-pip",str(venv)],
                                  capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            result=subprocess.run([str(venv/"Scripts/python.exe"),"-B","-m","unittest",
                                   "tests.test_windows_coordinated_process_lab.ProcessLabTests.test_real_worker_exit_refuses_observation"],
                                  cwd=ROOT,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_real_deadline_rolls_back(self):
        command=[fixture_python(),"-B","-c",
                 "import sys; from tools.windows_coordinated_process_lab import serve; serve(sys.argv[1],3)"]
        with tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
            with self.start(td,command) as (p,r,h):
                self.assertEqual(p.wait(timeout=12),0)
                self.finish(p)
                self.check(td,Phase.PREVIOUS_VERIFIED,PREVIOUS,["rollback_verified"])

    def test_real_worker_exit_refuses_observation(self):
        with tempfile.TemporaryDirectory(prefix="apl-process-lab-") as td:
            lab=Lab.create(td)
            with lab.exclusive():
                pair=ProcessPair(lab)
                try:
                    pair.start(0)
                    pair.start(1)
                    self.assertEqual(pair.observe()[0],PREVIOUS)
                    child=pair.workers[1][0]
                    child.kill()
                    child.wait(timeout=5)
                    with self.assertRaises(Rejected):
                        pair.observe()
                    self.assertEqual(lab.backup_count(),3)
                finally:
                    pair.close()
