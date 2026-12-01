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
$script:driverRegistered = $false
function Test-Elevated { return $true }
function Assert-Elevated {}
function Select-NativeLayout {}
function Assert-NativeInstallLayout {}
function Enter-NativeLifecycle { return $null }
function Get-MaintenanceRoot { return $env:APL_FIXTURE_ROOT }
function Assert-OwnedServiceIdentity {
    if ($env:APL_FIXTURE_MODE -eq "foreign") { throw "foreign fixture" }
}
function Assert-NoForeignWinDivertDriverService {}
function Get-WinDivertDriverImagePath {
    if ($script:driverRegistered) { return $InstalledDriverPath }
    return $null
}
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
    if ($env:APL_FIXTURE_MODE -eq "same") { throw "unexpected backup of identical stack" }
    $path = Join-Path $env:APL_FIXTURE_ROOT "backup"
    New-Item -ItemType Directory -Path $path | Out-Null
    return $path
}
function Stop-StackService {
    if ($env:APL_FIXTURE_MODE -eq "same") { throw "unexpected stop of identical stack" }
    if (-not $script:exists) { throw "missing fixture service" }
    $script:running = $false
}
function Start-StackService {
    $script:startCount++
    if ($env:APL_FIXTURE_MODE -in @("fresh-driver-rollback","fresh-driver-stuck")) {
        $script:driverRegistered = $true
        throw "injected failure after driver registration"
    }
    if ($env:APL_FIXTURE_MODE -eq "start-always-fails" -or
        ($env:APL_FIXTURE_MODE -eq "start-fails" -and $script:startCount -eq 1)) {
        throw "injected start failure"
    }
    $script:running = $true
}
function New-StackService { $script:exists = $true }
function Remove-OwnedService { $script:exists = $false; $script:running = $false }
function Remove-OwnedWinDivertDriverService {
    if ($script:driverRegistered) {
        Write-Diagnostic "FIXTURE driver removal"
        if ($env:APL_FIXTURE_MODE -ne "fresh-driver-stuck") { $script:driverRegistered = $false }
    }
}
function Copy-Item([string]$LiteralPath, [string]$Destination, [switch]$Force) {
    if ($env:APL_FIXTURE_MODE -eq "copy-fails" -and
        $LiteralPath -eq (Join-Path (Join-Path (Join-Path $env:APL_FIXTURE_ROOT "backup") "incoming") $ServiceFile) -and
        $Destination -eq (Join-Path $InstallRoot $ServiceFile)) {
        [IO.File]::WriteAllText($Destination,"partial")
        throw "injected partial copy"
    }
    Microsoft.PowerShell.Management\Copy-Item -LiteralPath $LiteralPath -Destination $Destination -Force:$Force
    if ($env:APL_FIXTURE_MODE -eq "staging-tamper" -and
        $Destination -eq (Join-Path (Join-Path (Join-Path $env:APL_FIXTURE_ROOT "backup") "incoming") $ServiceFile)) {
        [IO.File]::WriteAllText($Destination,"tampered")
    }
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
            if mode in ("same","same-stopped"):
                old = new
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
                "source_commit":("a" if mode in ("same","same-stopped") else "b")*40, "install_root":str(target),
                "service":{"name":"ArvectumProxyWinDivertRouting","filename":SERVICE,"sha256":sha(old)},
                "dependency":{"dll_sha256":sha(DEPS["WinDivert.dll"]),
                "driver_sha256":sha(DEPS["WinDivert64.sys"]),"license_sha256":sha(DEPS["WinDivert-LICENSE"]),
                "driver_signer_thumbprint":"fixture"}
            }).encode()
            if mode == "pending":
                (root/"rollback-existing").mkdir()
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
            success = mode in ("success","same","same-stopped")
            self.assertEqual(result.returncode,0 if success else 1,log)
            if mode == "fresh-driver-stuck":
                self.assertTrue(target.exists(),log)
                self.assertTrue((target/SERVICE).exists(),log)
                self.assertTrue((root/"backup"/"transaction.json").exists(),log)
                self.assertIn("Fresh rollback driver registration remains",log)
                self.assertIn("CRITICAL native rollback failed",log)
                return
            if mode == "fresh-driver-rollback":
                self.assertIn("FIXTURE driver removal",log)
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
                receipt=json.loads((root/"backup/transaction.json").read_text(encoding="utf-8"))
                self.assertEqual(receipt["schema"],"arvectum.proxy.native-recovery-intent.v1")
                self.assertEqual(receipt["phase"],"before_mutation")
                self.assertEqual(receipt["previous"]["service_hash"],sha(old))
                self.assertEqual(receipt["incoming_service_sha256"],sha(new))
                self.assertIn("CRITICAL native rollback failed",log)
            else:
                self.assertFalse((root/"backup").exists(),log)
            if not success and mode not in ("foreign","start-always-fails","staging-tamper","pending"):
                self.assertIn("native rollback verified",log)
            if mode == "pending":
                self.assertTrue((root/"rollback-existing").is_dir())
                self.assertIn("Unresolved native maintenance backup",log)
            if mode == "staging-tamper":
                self.assertIn("Protected incoming native snapshot mismatch",log)
                self.assertNotIn("native rollback verified",log)
            if success:
                self.assertIn("lifecycle PASS",log)
            if mode == "same":
                self.assertIn("exact native stack already running; no mutation",log)
                self.assertEqual(marker.read_bytes(),old_marker,log)
            if mode == "same-stopped":
                self.assertNotIn("exact native stack already running; no mutation",log)

    def test_upgrade_success(self): self.run_case("success")
    def test_copy_failure(self): self.run_case("copy-fails")
    def test_start_failure(self): self.run_case("start-fails")
    def test_restore_stopped_service(self): self.run_case("start-fails",running=False)
    def test_rollback_failure_preserves_backup(self): self.run_case("start-always-fails")
    def test_foreign_service(self): self.run_case("foreign")
    def test_fresh_success(self): self.run_case("success",existing=False)
    def test_fresh_start_failure(self): self.run_case("start-fails",existing=False)
    def test_fresh_copy_failure(self): self.run_case("copy-fails",existing=False)
    def test_fresh_driver_registration_removed_before_image_cleanup(self):
        self.run_case("fresh-driver-rollback",existing=False)

    def test_fresh_driver_registration_uncertainty_retains_image_and_receipt(self):
        self.run_case("fresh-driver-stuck",existing=False)


    def test_identical_running_stack_is_noop(self): self.run_case("same")
    def test_identical_stopped_stack_is_not_noop(self): self.run_case("same-stopped",running=False)


    def test_uninstall_requires_exact_snapshot(self):
        with tempfile.TemporaryDirectory(prefix="apl-native-uninstall-") as td:
            root=Path(td)
            target=root/"product/WinDivert"
            target.mkdir(parents=True)
            foreign=target/"foreign.txt"
            foreign.write_bytes(b"preserve")
            original=HELPER.read_text(encoding="utf-8-sig")
            anchor='try {\n    if ($Action -in @("Install", "Uninstall")'
            script=root/"fixture.ps1"
            script.write_text(original.replace(anchor,MOCKS+"\n"+anchor),encoding="utf-8-sig")
            env=dict(os.environ,APL_FIXTURE_ROOT=str(root),APL_FIXTURE_MODE="uninstall",
                     APL_FIXTURE_EXISTING="0",APL_FIXTURE_RUNNING="0")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            args=[str(ps),"-NoProfile","-File",str(script),"-Action","Uninstall"]
            result=subprocess.run(args,env=env,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,1)
            self.assertEqual(foreign.read_bytes(),b"preserve")
            foreign.unlink()
            target.rmdir()
            result=subprocess.run(args,env=env,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0)
            self.assertFalse(target.exists())

    def test_tampered_protected_stage_refused_before_mutation(self): self.run_case("staging-tamper")

    def test_real_exclusive_lock_blocks_second_handle_and_allows_recovery(self):
        with tempfile.TemporaryDirectory(prefix="apl-native-lock-") as td:
            root=Path(td)
            source=HELPER.read_text(encoding="utf-8-sig")
            anchor='try {\n    if ($Action -in @("Install", "Uninstall")'
            script=root/"lock-fixture.ps1"
            script.write_text(source[:source.index(anchor)]+r"""
function Get-MaintenanceRoot { return $env:APL_FIXTURE_ROOT }
$first = Enter-NativeLifecycle
try {
    $rejected = $false
    try { $second = Enter-NativeLifecycle; $second.Dispose() }
    catch { $rejected = $true }
    if (-not $rejected) { throw "lock failed to exclude concurrent handle" }
} finally { $first.Dispose() }
$third = Enter-NativeLifecycle
$third.Dispose()
Write-Output "LOCK PASS"
""",encoding="utf-8-sig")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script),"-Action","Status"],
                env=dict(os.environ,APL_FIXTURE_ROOT=str(root)),capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"LOCK PASS",result.stdout)

    def test_pending_backup_refuses_new_maintenance(self): self.run_case("pending")

    def test_framework_acl_readback_without_security_module(self):
        with tempfile.TemporaryDirectory(prefix="apl-native-acl-read-") as td:
            root=Path(td)
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            source=HELPER.read_text(encoding="utf-8-sig")
            start=source.index("function Assert-AdminDirectory")
            end=source.index("function Get-MaintenanceRoot",start)
            self.assertIn("[IO.Directory]::GetAccessControl($path)",source[start:end])
            self.assertNotIn("Get-Acl",source[start:end])
            script=root/"acl-read.ps1"
            script.write_text(r"""
$ErrorActionPreference = 'Stop'
$acl = [IO.Directory]::GetAccessControl($env:APL_FIXTURE_ROOT)
if (-not $acl.GetOwner([Security.Principal.SecurityIdentifier]).Value) {
    throw "missing ACL owner"
}
if (Get-Module Microsoft.PowerShell.Security) {
    throw "unexpected Security module load"
}
Write-Output "ACL READ PASS"
""",encoding="utf-8-sig")
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script)],
                env=dict(os.environ,APL_FIXTURE_ROOT=str(root)),capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"ACL READ PASS",result.stdout)

    def test_protected_layout_and_acl_descriptor(self):
        with tempfile.TemporaryDirectory(prefix="apl-native-image-layout-") as td:
            root=Path(td)
            source=HELPER.read_text(encoding="utf-8-sig")
            anchor='try {\n    if ($Action -in @("Install", "Uninstall")'
            script=root/"layout-fixture.ps1"
            script.write_text(source[:source.index(anchor)]+r"""
$LegacyProductRoot = Join-Path $env:APL_FIXTURE_ROOT "legacy"
$ProtectedProductRoot = Join-Path $env:APL_FIXTURE_ROOT "protected"
Select-NativeLayout
if (-not $ProtectedLayout -or $ProductRoot -ne $ProtectedProductRoot) { throw "fresh selection mismatch" }
New-Item -ItemType Directory -Path $LegacyProductRoot | Out-Null
Select-NativeLayout
if (-not $ProtectedLayout) { throw "empty legacy parent selected" }
New-Item -ItemType File -Path (Join-Path $LegacyProductRoot "windivert-stack.json") | Out-Null
Select-NativeLayout
if ($ProtectedLayout -or $ProductRoot -ne $LegacyProductRoot) { throw "legacy selection mismatch" }
New-Item -ItemType Directory -Path $ProtectedProductRoot | Out-Null
$rejected=$false
try { Select-NativeLayout } catch { $rejected=$true }
if (-not $rejected) { throw "ambiguous layout accepted" }
foreach ($directory in @($true,$false)) {
    $acl=New-ImageAcl $directory
    Assert-ImageAclDescriptor $acl $directory
    $sid=New-Object Security.Principal.SecurityIdentifier("S-1-5-32-545")
    $rule=New-Object Security.AccessControl.FileSystemAccessRule($sid,"Write","Allow")
    $acl.AddAccessRule($rule)
    $rejected=$false
    try { Assert-ImageAclDescriptor $acl $directory } catch { $rejected=$true }
    if (-not $rejected) { throw "writable image accepted" }
    $acl=New-ImageAcl $directory
    $acl.SetOwner($sid)
    $rejected=$false
    try { Assert-ImageAclDescriptor $acl $directory } catch { $rejected=$true }
    if (-not $rejected) { throw "untrusted owner accepted" }
}
Write-Output "LAYOUT AND ACL PASS"
""",encoding="utf-8-sig")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script),"-Action","Status"],
                                  env=dict(os.environ,APL_FIXTURE_ROOT=str(root)),capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"LAYOUT AND ACL PASS",result.stdout)

    def test_bounded_archive_download_retry(self):
        with tempfile.TemporaryDirectory(prefix="apl-native-download-") as td:
            root=Path(td)
            source=(ROOT/"tools/stage_windows_windivert.ps1").read_text(encoding="utf-8-sig")
            start=source.index("function Receive-PinnedArchive")
            end=source.index("$TempRoot = Join-Path",start)
            script=root/"download-fixture.ps1"
            script.write_text(source[start:end]+r"""
$ErrorActionPreference="Stop"
$ReleaseUrl="https://github.com/basil00/WinDivert/releases/download/v2.2.2/WinDivert-2.2.2-A.zip"
$script:count=0
$script:failures=2
function Start-Sleep([int]$Seconds) {}
function Invoke-WebRequest([string]$Uri,[string]$OutFile,[switch]$UseBasicParsing,[int]$TimeoutSec) {
    $script:count++
    if ($TimeoutSec -ne 90) { throw "unbounded request" }
    if ($script:count -eq 1 -and $Uri -cne $ReleaseUrl) { throw "first URL mismatch" }
    if ($script:count -gt 1 -and -not $Uri.StartsWith($ReleaseUrl+"?apl_retry=")) { throw "retry URL mismatch" }
    if (Test-Path -LiteralPath $OutFile) { throw "partial retained" }
    [IO.File]::WriteAllText($OutFile,"fixture")
    if ($script:count -le $script:failures) { throw "synthetic network failure" }
}
$path=Join-Path $env:APL_FIXTURE_ROOT "archive.zip"
Receive-PinnedArchive $path
if ($count -ne 3 -or [IO.File]::ReadAllText($path) -ne "fixture") { throw "retry failed" }
Remove-Item -LiteralPath $path
$script:count=0
$script:failures=9
$rejected=$false
try { Receive-PinnedArchive $path } catch { $rejected=$_.Exception.Message -like "*after three attempts*" }
if (-not $rejected -or $count -ne 3 -or (Test-Path -LiteralPath $path)) { throw "retry exhaustion failed" }
Write-Output "RETRY PASS"
""",encoding="utf-8-sig")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script)],
                                  env=dict(os.environ,APL_FIXTURE_ROOT=str(root)),capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"RETRY PASS",result.stdout)

    def test_service_control_dacl_classifier(self):
        with tempfile.TemporaryDirectory(prefix="apl-scm-acl-fixture-") as td:
            source=HELPER.read_text(encoding="utf-8-sig")
            script=Path(td)/"scm-fixture.ps1"
            start=source.index("function Assert-ServiceDacl")
            end=source.index("function Assert-ServiceControlBoundary",start)
            script.write_text("$ErrorActionPreference='Stop'\n"+source[start:end]+r"""
$good="D:(A;;CCLCSWRPWPDTLOCRRC;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWLOCRRC;;;IU)(A;;CCLCSWLOCRRC;;;SU)"
Assert-ServiceDacl $good
Assert-ServiceDacl ("O:BA"+$good)
foreach ($grant in @("DC","RP","WP","DT","SD","WD","WO","GW","GA")) {
    $rejected=$false
    try { Assert-ServiceDacl ($good+"(A;;"+$grant+";;;BU)") } catch { $rejected=$true }
    if (-not $rejected) { throw "unexpected untrusted service grant: $grant" }
}
foreach ($bad in @("O:BU"+$good,"O:BA","D:NO_ACCESS_CONTROL")) {
    $rejected=$false
    try { Assert-ServiceDacl $bad } catch { $rejected=$true }
    if (-not $rejected) { throw "unexpected invalid descriptor acceptance" }
}
Write-Output "SERVICE DACL PASS"
""",encoding="utf-8-sig")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script)],
                                  capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"SERVICE DACL PASS",result.stdout)
