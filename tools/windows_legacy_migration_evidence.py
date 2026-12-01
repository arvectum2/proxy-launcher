"""Read-only exact predecessor evidence for Windows legacy migration.

Digest and commit must come from an independent governed source. This is
evidence collection, not an elevation, execution or migration authority.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import zipfile

APP = "Arvectum Proxy Launcher.exe"
SERVICE = "ArvectumProxyWinDivertRoutingService.exe"
SETUP = "Arvectum-Proxy-Launcher-"
APP_MANIFEST = "installer-payload/build_manifest.json"
NATIVE_MANIFEST = "windows-windivert-stack/windivert-stack-build.json"
DEPENDENCY = "windows-windivert-stack/windivert-dependency.json"

def digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", value):
        raise ValueError("invalid SHA256 identity")
    return value.lower()

def plain_file(path):
    path = Path(path)
    for entry in (path, *path.parents):
        if entry.is_symlink() or (entry.exists() and
            getattr(entry.stat(follow_symlinks=False), "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("reparse point in evidence path")
    if not path.is_file():
        raise ValueError("required evidence file absent")
    return path

def sha(path):
    with plain_file(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

def archive_identity(path, expected_sha, commit):
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("invalid source commit")
    actual = sha(path)
    if actual != digest(expected_sha):
        raise ValueError("independent archive digest mismatch")
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if (len(infos)>32 or sum(info.file_size for info in infos)>300_000_000
                or len(set(n.casefold() for n in names)) != len(names)):
            raise ValueError("archive entries ambiguous or oversized")
        for info in infos:
            n=info.filename
            if (n.startswith("/") or "\\" in n or ":" in n or
                    any(part in ("", ".", "..") for part in n.split("/")) or
                    stat.S_ISLNK(info.external_attr>>16)):
                raise ValueError("unexpected archive path")
        if archive.testzip() is not None:
            raise ValueError("archive CRC mismatch")
        def manifest(name):
            if archive.getinfo(name).file_size>65536:
                raise ValueError("oversized manifest")
            def unique(pairs):
                out={}
                for key,value in pairs:
                    if key in out:
                        raise ValueError("duplicate manifest key")
                    out[key]=value
                return out
            return json.loads(archive.read(name).decode("utf-8-sig"),object_pairs_hook=unique)
        app, native = manifest(APP_MANIFEST), manifest(NATIVE_MANIFEST)
        if app.get("source_commit") != commit or native.get("source_commit") != commit:
            raise ValueError("manifest commit mismatch")
        if (native.get("schema") != "arvectum.proxy.windows-windivert-build.v1"
                or native.get("version") != "2.2.2"
                or native["service"]["filename"] != SERVICE
                or app.get("windivert_stack_enabled") is not True):
            raise ValueError("native manifest profile mismatch")
        service_hash=digest(native["service"]["sha256"])
        dep_hash=digest(native["dependency_manifest_sha256"])
        if (digest(app["windivert_service_sha256"]) != service_hash or
                digest(app["windivert_dependency_manifest_sha256"]) != dep_hash or
                hashlib.sha256(archive.read(DEPENDENCY)).hexdigest()!=dep_hash):
            raise ValueError("native manifest binding mismatch")
        setups=[n for n in names if n.startswith("installer/"+SETUP) and n.endswith("-setup.exe")]
        if len(setups)!=1:
            raise ValueError("exact setup missing or ambiguous")
        with archive.open(setups[0]) as stream:
            setup_hash=hashlib.file_digest(stream,"sha256").hexdigest()
        if sha(path)!=actual:
            raise ValueError("archive changed during observation")
        return {"source_commit":commit,"archive_sha256":actual,"setup_sha256":setup_hash,
                "app_sha256":digest(app["application_sha256"]),"service_sha256":service_hash,
                "dependency_manifest_sha256":dep_hash}

def compare_installed(identity, app, native, dependency):
    observed={"app_sha256":sha(app),"service_sha256":sha(native),
              "dependency_manifest_sha256":sha(dependency)}
    return {"observed":observed,"matches":all(observed[k]==identity[k] for k in observed)}

def installed_paths():
    if os.name!="nt":
        raise ValueError("Windows observation required")
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
                        0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
        common=winreg.QueryValueEx(key,"Common AppData")[0]
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r"SOFTWARE\Microsoft\Windows\CurrentVersion",
                        0,winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
        pf=winreg.QueryValueEx(key,"ProgramFilesDir")[0]
    legacy=Path(common)/"Arvectum"/"ProxyLauncher"/"WinDivert"
    if os.path.lexists(Path(pf)/"Arvectum-WinDivert"):
        raise ValueError("protected location already exists; not a legacy-only host")
    app=Path(os.environ["LOCALAPPDATA"])/"Programs"/"ArvectumProxyLauncher"/APP
    return app,legacy/SERVICE,legacy/"windivert-dependency.json"

def signature_status(path):
    ps=Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    # No execution of the observed file. Pass path via environment, not script source.
    result=subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",
        "$ErrorActionPreference='Stop'; (Get-AuthenticodeSignature -LiteralPath $env:APL_EVIDENCE_FILE).Status.ToString()"],
        env=dict(os.environ,APL_EVIDENCE_FILE=str(plain_file(path))),capture_output=True,
        text=True,timeout=15,check=True)
    return result.stdout.strip()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifact-zip",type=Path,required=True)
    p.add_argument("--expected-sha256",required=True)
    p.add_argument("--expected-commit",required=True)
    args=p.parse_args()
    identity=archive_identity(args.artifact_zip,args.expected_sha256,args.expected_commit)
    app,native,dependency=installed_paths()
    comparison=compare_installed(identity,app,native,dependency)
    signatures={"application":signature_status(app),"native_service":signature_status(native)}
    # Re-read after signature checks to reject observed drift.
    if compare_installed(identity,app,native,dependency)!=comparison:
        raise ValueError("installed evidence changed during observation")
    print(json.dumps({"schema":"arvectum.proxy.legacy-migration-evidence.v1",
        "artifact":identity,"installed":comparison,"signature_status":signatures,
        "migration_authorized":False,
        "result":"MATCHED_BYTES_REVIEW_REQUIRED" if comparison["matches"] else "PREDECESSOR_MISMATCH",
        "limitations":"Independent digest provenance, signature chain/publisher policy, secure destination, SCM/driver and coordinated recovery must be separately accepted. Never authorizes elevation."},indent=2))

if __name__=="__main__":
    main()
