"""Native transaction file operations with isolated SCM/dependency fixtures."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "installer/windivert_service_helper.ps1"
MOCKS = r"""
$ProductRoot = Join-Path $env:APL_FIXTURE_ROOT "product"
$InstallRoot = Join-Path $ProductRoot "WinDivert"
$MarkerPath = Join-Path $ProductRoot "windivert-stack.json"
$InstalledDriverPath = Join-Path $InstallRoot "WinDivert64.sys"
$DiagnosticLogPath = Join-Path $env:APL_FIXTURE_ROOT "log.txt"
$script:exists = $env:APL_FIXTURE_EXISTING -eq "1"
$script:running = $env:APL_FIXTURE_RUNNING -eq "1"
$script:startCount = 0
function Test-Elevated { return $true }
function Assert-Elevated {}
function Assert-OwnedServiceIdentity {
    if ($env:APL_FIXTURE_MODE -eq "foreign") { throw "foreign fixture" }
}
function Assert-NoForeignWinDivertDriverService {}
function Get-WinDivertDriverImagePath { return $null }
function Get-OwnedService {
    if ($script:exists) {
        return [pscustomobject]@{Status = $(if ($script:running) {"Running"} else {"Stopped"})}
    }
}
function Verify-Source([string]$Directory) {
    return [ordered]@{
        source = $Directory
        service_sha256 = Get-Sha256 (Join-Path $Directory $ServiceFile)
        dll_sha256 = Get-Sha256 (Join-Path $Directory "WinDivert.dll")
        driver_sha256 = Get-Sha256 (Join-Path $Directory "WinDivert64.sys")
        license_sha256 = Get-Sha256 (Join-Path $Directory "WinDivert-LICENSE")
        driver_signer_thumbprint = "fixture"
    }
}
function New-ProtectedBackup {
    $path = Join-Path $env:APL_FIXTURE_ROOT "backup"
    New-Item -ItemType Directory -Path $path | Out-Null
    return $path
}
function Stop-StackService {
    if (-not $script:exists) { throw "missing fixture service" }
    $script:running = $false
}
function Start-StackService {
    $script:startCount++
    if ($env:APL_FIXTURE_MODE -eq "start-always-fails" -or
        ($env:APL_FIXTURE_MODE -eq "start-fails" -and $script:startCount -eq 1)) {
        throw "injected start failure"
    }
    $script:running = $true
}
function New-StackService { $script:exists = $true }
function Remove-OwnedService { $script:exists = $false; $script:running = $false }
function Copy-Item([string]$LiteralPath, [string]$Destination, [switch]$Force) {
    if ($env:APL_FIXTURE_MODE -eq "copy-fails" -and
        $LiteralPath -eq (Join-Path $SourceDirectory $ServiceFile) -and
        $Destination -eq (Join-Path $InstallRoot $ServiceFile)) {
        [IO.File]::WriteAllText($Destination,"partial")
        throw "injected partial copy"
    }
    Microsoft.PowerShell.Management\Copy-Item -LiteralPath $LiteralPath -Destination $Destination -Force:$Force
}
"""
SERVICE = "ArvectumProxyWinDivertRoutingService.exe"
DEPS = {"WinDivert.dll": b"dll", "WinDivert64.sys": b"driver",
        "WinDivert-LICENSE": b"license", "windivert-dependency.json": b"dependency"}

def sha(data): return hashlib.sha256(data).hexdigest().upper()

@unittest.skipUnless(os.name == "nt", "PowerShell native transaction fixture")
class NativeTransactionTests(unittest.TestCase):
    def run_case(self, mode, existing=True, running=True):
        with tempfile.TemporaryDirectory(prefix="apl-native-txn-") as td:
            root = Path(td)
            source = root / "source"
            target = root / "product/WinDivert"
            marker = target.parent / "windivert-stack.json"
            source.mkdir()
            old, new = b"previous service", b"candidate service"
            for name, data in DEPS.items():
                (source/name).write_bytes(data)
            (source/SERVICE).write_bytes(new)
            (source/"windivert-stack-build.json").write_text(json.dumps({
                "schema":"arvectum.proxy.windows-windivert-build.v1","version":"2.2.2",
                "source_commit":"a"*40, "service":{"filename":SERVICE,"sha256":sha(new)},
                "dependency_manifest_sha256":sha(DEPS["windivert-dependency.json"])
            }),encoding="utf-8")
            old_marker = json.dumps({
                "schema":"arvectum.proxy.windows-windivert-stack.v1","version":"2.2.2",
                "source_commit":"b"*40, "install_root":str(target),
                "service":{"name":"ArvectumProxyWinDivertRouting","filename":SERVICE,"sha256":sha(old)},
                "dependency":{"dll_sha256":sha(DEPS["WinDivert.dll"]),
                "driver_sha256":sha(DEPS["WinDivert64.sys"]),"license_sha256":sha(DEPS["WinDivert-LICENSE"]),
                "driver_signer_thumbprint":"fixture"}
            }).encode()
            if existing:
                target.mkdir(parents=True)
                for name,data in DEPS.items():
                    (target/name).write_bytes(data)
                (target/SERVICE).write_bytes(old)
                marker.write_bytes(old_marker)
            original = HELPER.read_text(encoding="utf-8-sig")
            anchor = 'try {\n    if ($Action -in @("Install", "Uninstall")'
            self.assertEqual(original.count(anchor),1)
            script = root/"fixture.ps1"
            script.write_text(original.replace(anchor,MOCKS+"\n"+anchor),encoding="utf-8-sig")
            env = dict(os.environ, APL_FIXTURE_ROOT=str(root), APL_FIXTURE_MODE=mode,
                       APL_FIXTURE_EXISTING="1" if existing else "0",
                       APL_FIXTURE_RUNNING="1" if running and existing else "0")
            ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result = subprocess.run([str(ps),"-NoProfile","-File",str(script),"-Action","Install",
                "-SourceDirectory",str(source),"-SourceCommit","a"*40],env=env,capture_output=True,timeout=30)
            log = (root/"log.txt").read_text(encoding="utf-8-sig")
            success = mode == "success"
            self.assertEqual(result.returncode,0 if success else 1,log)
            self.assertEqual(target.exists(), existing or success,log)
            self.assertEqual(marker.exists(), existing or success,log)
            if target.exists():
                self.assertEqual((target/SERVICE).read_bytes(),new if success else old,log)
                for name,data in DEPS.items():
                    self.assertEqual((target/name).read_bytes(),data,log)
            if existing and not success:
                self.assertEqual(marker.read_bytes(),old_marker,log)
            if mode == "start-always-fails":
                self.assertTrue((root/"backup"/SERVICE).exists(),log)
                self.assertIn("CRITICAL native rollback failed",log)
            else:
                self.assertFalse((root/"backup").exists(),log)
            if not success and mode not in ("foreign","start-always-fails"):
                self.assertIn("native rollback verified",log)
            if success:
                self.assertIn("lifecycle PASS",log)

    def test_upgrade_success(self): self.run_case("success")
    def test_copy_failure(self): self.run_case("copy-fails")
    def test_start_failure(self): self.run_case("start-fails")
    def test_restore_stopped_service(self): self.run_case("start-fails",running=False)
    def test_rollback_failure_preserves_backup(self): self.run_case("start-always-fails")
    def test_foreign_service(self): self.run_case("foreign")
    def test_fresh_success(self): self.run_case("success",existing=False)
    def test_fresh_start_failure(self): self.run_case("start-fails",existing=False)
    def test_fresh_copy_failure(self): self.run_case("copy-fails",existing=False)
