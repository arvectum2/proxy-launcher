"""Real process-exit tests against non-executable disposable fixtures."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from tools.windows_coordinated_handover_contract import Phase, Rejected
from tools.windows_coordinated_handover_lab import Lab, PREVIOUS, CANDIDATE

ROOT = Path(__file__).resolve().parents[1]
CHILD = """
import os,sys
from tools.windows_coordinated_handover_lab import Lab
lab=Lab(sys.argv[1])
def fault(point):
    if point == sys.argv[3]:
        os._exit(73)
getattr(lab,sys.argv[2])(fault)
"""

class CoordinatedLabTests(unittest.TestCase):
    def crash(self, root, action, point):
        p = subprocess.run([sys.executable,"-B","-c",CHILD,str(root),action,point],
                           cwd=ROOT,capture_output=True,timeout=15)
        self.assertEqual(p.returncode,73,(point,p.stderr))

    def inspect(self, lab, phase, pair, count):
        with lab.exclusive():
            self.assertEqual(lab.state().phase,phase)
            self.assertEqual(lab.observe(),pair)
            self.assertEqual(lab.backup_count(),count)

    def test_success_and_repeated_terminal_readback(self):
        with tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
            lab=Lab.create(td)
            lab.apply()
            self.inspect(lab,Phase.COMMITTED,CANDIDATE,0)
            self.assertEqual(Lab(td).recover(),Phase.COMMITTED)
            with self.assertRaises(Rejected):
                lab.apply()

    def test_process_death_before_commit(self):
        for point,phase in (
            ("after_admission",Phase.PREPARED),("after_stop",Phase.PREPARED),
            ("native_before_receipt",Phase.PREPARED),
            ("native_after_receipt",Phase.NATIVE_APPLIED),
            ("application_before_start",Phase.NATIVE_APPLIED),
            ("application_before_receipt",Phase.NATIVE_APPLIED),
            ("application_after_receipt",Phase.APPLICATION_VERIFIED),
        ):
            with self.subTest(point=point), tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
                Lab.create(td)
                self.crash(td,"apply",point)
                lab=Lab(td)
                with lab.exclusive():
                    self.assertEqual(lab.state().phase,phase)
                    self.assertEqual(lab.backup_count(),3)
                with self.assertRaises(Rejected):
                    lab.apply()
                self.assertEqual(lab.recover(),Phase.PREVIOUS_VERIFIED)
                self.inspect(lab,Phase.PREVIOUS_VERIFIED,PREVIOUS,0)
                self.assertEqual(Lab(td).recover(),Phase.PREVIOUS_VERIFIED)

    def test_process_death_after_commit(self):
        for point,count in (("commit_before_cleanup",3),("commit_after_cleanup",0)):
            with self.subTest(point=point), tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
                Lab.create(td)
                self.crash(td,"apply",point)
                lab=Lab(td)
                self.inspect(lab,Phase.COMMITTED,CANDIDATE,count)
                self.assertEqual(lab.recover(),Phase.COMMITTED)
                self.inspect(lab,Phase.COMMITTED,CANDIDATE,0)

    def test_process_death_during_rollback(self):
        for point,phase in (
            ("rollback_before_restore",Phase.ROLLBACK_PENDING),
            ("rollback_native_restored",Phase.ROLLBACK_PENDING),
            ("rollback_before_receipt",Phase.ROLLBACK_PENDING),
            ("rollback_after_receipt",Phase.PREVIOUS_VERIFIED),
        ):
            with self.subTest(point=point), tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
                Lab.create(td)
                self.crash(td,"apply","application_after_receipt")
                self.crash(td,"recover",point)
                lab=Lab(td)
                with lab.exclusive():
                    self.assertEqual(lab.state().phase,phase)
                    self.assertEqual(lab.backup_count(),3)
                self.assertEqual(lab.recover(),Phase.PREVIOUS_VERIFIED)
                self.inspect(lab,Phase.PREVIOUS_VERIFIED,PREVIOUS,0)

    def test_actual_process_lock_excludes_second_writer(self):
        with tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
            lab=Lab.create(td)
            code = """
import sqlite3,sys
from tools.windows_coordinated_handover_lab import Lab
try:
    Lab(sys.argv[1]).apply()
except sqlite3.OperationalError as exc:
    if 'locked' not in str(exc): raise
    sys.exit(74)
"""
            with lab.exclusive():
                p=subprocess.run([sys.executable,"-B","-c",code,td],
                                 cwd=ROOT,capture_output=True,timeout=10)
                self.assertEqual(p.returncode,74,p.stderr)
                self.assertEqual(lab.observe(),PREVIOUS)
                self.assertEqual(lab.backup_count(),3)
            lab.apply()
            self.inspect(lab,Phase.COMMITTED,CANDIDATE,0)

    def test_bad_backup_and_unknown_image_refuse_recovery(self):
        for kind in ("backup","image","staging","journal","observation","session"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
                lab=Lab.create(td)
                self.crash(td,"apply","native_after_receipt")
                with lab.exclusive():
                    if kind=="backup":
                        with lab._db() as db:
                            db.execute("UPDATE backup SET data=? WHERE name='native.fixture'",(b"bad",))
                    elif kind=="image":
                        (Path(td)/"native.fixture").write_bytes(b"unexpected")
                    elif kind=="staging":
                        (Path(td)/"app.fixture.tmp").write_bytes(b"partial")
                    else:
                        with lab._db() as db:
                            if kind=="journal":
                                db.execute("UPDATE events SET seq=9 WHERE seq=1")
                            elif kind=="observation":
                                db.execute("UPDATE events SET observation='null' WHERE seq=1")
                            else:
                                db.execute("UPDATE events SET session=? WHERE seq=1",("f"*32,))
                    before={p.name:p.read_bytes() for p in Path(td).glob("*.fixture*")}
                with self.assertRaises(Rejected):
                    lab.recover()
                with lab.exclusive():
                    self.assertEqual(lab.backup_count(),3)
                    self.assertEqual(before,{p.name:p.read_bytes() for p in Path(td).glob("*.fixture*")})

    def test_terminal_drift_does_not_discard_backup(self):
        with tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as td:
            lab=Lab.create(td)
            self.crash(td,"apply","commit_before_cleanup")
            with lab.exclusive():
                (Path(td)/"runtime.fixture").write_bytes(b"00")
            with self.assertRaises(Rejected):
                lab.recover()
            with lab.exclusive():
                self.assertEqual(lab.state().phase,Phase.COMMITTED)
                self.assertEqual(lab.backup_count(),3)

    def test_sessions_are_distinct_and_persisted(self):
        with tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as a, tempfile.TemporaryDirectory(prefix="apl-coord-lab-") as b:
            first, second = Lab.create(a), Lab.create(b)
            with first.exclusive():
                identity = first.state().authority
            with second.exclusive():
                self.assertNotEqual(identity,second.state().authority)
            reopened=Lab(a)
            with reopened.exclusive():
                self.assertEqual(identity,reopened.state().authority)
