"""Operational migration evidence validation; no executable fixtures."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tools import windows_legacy_migration_evidence as e

COMMIT="a"*40
def digest(b):
    return hashlib.sha256(b).hexdigest()

class LegacyEvidenceTests(unittest.TestCase):
    def fixture(self,root,change=None,extra=None):
        dependency=b'{"fixture":true}'
        app=b"synthetic non-executable application"
        native=b"synthetic non-executable native"
        m={"source_commit":COMMIT,"application_sha256":digest(app),
           "windivert_stack_enabled":True,"windivert_service_sha256":digest(native),
           "windivert_dependency_manifest_sha256":digest(dependency)}
        n={"schema":"arvectum.proxy.windows-windivert-build.v1","version":"2.2.2",
           "source_commit":COMMIT,"service":{"filename":e.SERVICE,"sha256":digest(native)},
           "dependency_manifest_sha256":digest(dependency)}
        if change: change(m,n)
        path=root/"artifact.zip"
        with zipfile.ZipFile(path,"w") as z:
            z.writestr(e.APP_MANIFEST,json.dumps(m))
            z.writestr(e.NATIVE_MANIFEST,json.dumps(n))
            z.writestr(e.DEPENDENCY,dependency)
            z.writestr("installer/Arvectum-Proxy-Launcher-0.2.17-windows-x64-setup.exe",b"not executable")
            if extra: z.writestr(extra,b"x")
        files=[]
        for i,b in enumerate((app,native,dependency)):
            f=root/str(i)
            f.write_bytes(b)
            files.append(f)
        return path,files

    def test_archive_and_installed_identity(self):
        with tempfile.TemporaryDirectory() as td:
            path,files=self.fixture(Path(td).resolve())
            identity=e.archive_identity(path,e.sha(path),COMMIT)
            self.assertTrue(e.compare_installed(identity,*files)["matches"])
            files[1].write_bytes(b"changed")
            self.assertFalse(e.compare_installed(identity,*files)["matches"])

    def test_independent_digest_and_commit(self):
        with tempfile.TemporaryDirectory() as td:
            path,_=self.fixture(Path(td).resolve())
            for sha,commit in (("0"*64,COMMIT),(e.sha(path),"b"*40)):
                with self.assertRaises(ValueError):
                    e.archive_identity(path,sha,commit)

    def test_conflicting_manifest(self):
        for change in (lambda a,n:n["service"].update(sha256="1"*64),
                       lambda a,n:n.update(dependency_manifest_sha256="2"*64),
                       lambda a,n:n["service"].update(filename="foreign.exe"),
                       lambda a,n:a.update(windivert_stack_enabled=False)):
            with tempfile.TemporaryDirectory() as td:
                path,_=self.fixture(Path(td).resolve(),change)
                with self.assertRaises(ValueError):
                    e.archive_identity(path,e.sha(path),COMMIT)

    def test_ambiguous_and_unsafe_archive_paths(self):
        for extra in ("../foreign","C:/foreign",e.APP_MANIFEST.upper()):
            with tempfile.TemporaryDirectory() as td:
                path,_=self.fixture(Path(td).resolve(),extra=extra)
                with self.assertRaises(ValueError):
                    e.archive_identity(path,e.sha(path),COMMIT)
