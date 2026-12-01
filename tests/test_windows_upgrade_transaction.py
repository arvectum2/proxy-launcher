"""Execute upgrade_helper file operations with mocked native/runtime operations."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "installer/upgrade_helper.ps1"
MOCKS = r"""
$script:stopped = $false
$script:nativeAttempted = $false
function Assert-NativeInstallAdmission {
  if ($env:APL_TEST_MODE -eq "legacy-layout") { throw "Legacy WinDivert installation requires separately verified migration; in-place install refused." }
}
function Get-NativeHandoverIdentity {
  if ($script:nativeAttempted) {
    if ($env:APL_TEST_MODE -eq 'native-unknown') { throw 'fixture native identity unavailable' }
    if ($env:APL_TEST_MODE -like 'native-removed*') { return 'absent' }
    if ($env:APL_TEST_MODE -in @('restart-fails','native-changed')) { return 'different native identity' }
  }
  return 'original native identity'
}
function Get-RecoveryBackups {
  if ($env:APL_TEST_ACTIVE -eq '1' -and -not $script:stopped) { return 'synthetic-backup' }
}
function Get-RunValue([string]$Name) { return $null }
function Invoke-PreviousRollback([string]$ExistingExe) {
  Write-InstallLog 'FIXTURE previous rollback'
  if ($env:APL_TEST_MODE -eq 'stop-fails') { throw 'synthetic previous rollback failure' }
  $script:stopped = $true
  if ($env:APL_TEST_MODE -eq 'native-removed-new-journal') {
    Set-Content -LiteralPath (Join-Path $StateRoot 'windows_windivert_routing_ownership.json') -Value '{}'
  }
}
function Remove-StaleRecoveryRun([string]$ExpectedExe) {}
function Clear-StaleMaintenanceState([string]$ExpectedExe) {}
function Start-RuntimeAndVerify([string]$Exe, [string]$Label) {
  Write-InstallLog "FIXTURE restart $Label"
  if ($Label -eq 'new-version' -and $env:APL_TEST_MODE -in @('restart-fails','restart-fails-same','target-stop-fails')) { throw 'synthetic restart failure' }
  if ($Label -eq 'previous-version recovery' -and (Get-Sha256 $Exe) -ine $env:APL_TEST_PREVIOUS_SHA) { throw 'fixture old EXE not restored' }
}
function Stop-TargetRuntimeBestEffort([string]$Exe) {
  Write-InstallLog 'FIXTURE stop incoming'
  if ($env:APL_TEST_MODE -eq 'target-stop-fails') { throw 'injected stop failure' }
}
function Start-Process([string]$FilePath, [string]$ArgumentList, [switch]$Wait, [switch]$PassThru) {
  if ($FilePath -notlike '*\powershell.exe' -or $ArgumentList -notlike '* -Action Install -SourceDirectory *' -or
      -not $Wait -or -not $PassThru -or -not $script:stopped) { throw 'unexpected native invocation' }
  $old = Join-Path $InstallRoot 'Arvectum Proxy Launcher.exe'
  if ($env:APL_TEST_PREVIOUS_SHA -and (Get-Sha256 $old) -ine $env:APL_TEST_PREVIOUS_SHA) { throw 'application replaced before native consent' }
  $script:nativeAttempted = $true
  Write-InstallLog 'FIXTURE native invocation'
  return [pscustomobject]@{ExitCode = $(if ($env:APL_TEST_MODE -in @('native-fails','native-changed','native-unknown') -or $env:APL_TEST_MODE -like 'native-removed*') { 1 } else { 0 })}
}
"""

@unittest.skipUnless(os.name == "nt", "Windows PowerShell transaction fixture")
class WindowsUpgradeTransactionTests(unittest.TestCase):
    def run_case(self, mode, existing=True, active=False, corrupt=False, cached=False, stale=False):
        with tempfile.TemporaryDirectory(prefix="apl-upgrade-transaction-") as td:
            root = Path(td)
            payload, target, local = (root / x for x in ("payload", "install", "local"))
            native = payload / "windivert"
            native.mkdir(parents=True)
            target.mkdir()
            local.mkdir()
            exe = target / "Arvectum Proxy Launcher.exe"
            mf = target / "build_manifest.json"
            repair = target / "Arvectum Proxy Launcher Repair.exe"
            old, old_mf, new = b"old executable", b'{"version":"0.2.16"}', b"new executable"
            if existing:
                exe.write_bytes(old)
                mf.write_bytes(old_mf)
                repair.write_bytes(b"old repair")
            if mode == "native-removed-exclusions":
                (local/"Arvectum/ProxyLauncher").mkdir(parents=True)
                (local/"Arvectum/ProxyLauncher/app_exclusions.json").write_text("{}")
            source = HELPER.read_text(encoding="utf-8-sig")
            anchor = "try {\n  Write-InstallLog '=== INSTALL SESSION START'"
            self.assertEqual(source.count(anchor), 1)
            helper = payload / "upgrade_helper.ps1"
            mocks = MOCKS
            if stale:
                self.assertTrue(cached and existing and not active)
                (local/"Arvectum/ProxyLauncher").mkdir(parents=True)
                (local/"Arvectum/ProxyLauncher/proxy_core.pid").write_text("2147483646")
                for suffix in (".old",".new"):
                    Path(str(exe)+suffix).write_bytes(b"stale")
                import re
                for name in ("Get-RunValue","Invoke-PreviousRollback","Remove-StaleRecoveryRun","Clear-StaleMaintenanceState"):
                    mocks,n=re.subn(r"(?m)^function "+name+r"\([^)]*\) \{.*?^\}|\A(?!)","",mocks,flags=re.S) if name=="Invoke-PreviousRollback" else re.subn(r"(?m)^function "+name+r"\([^)]*\) \{[^\n]*\}\n","",mocks)
                    self.assertEqual(n,1,name)
                mocks += r"""
$script:recoveryValue = '"' + (Join-Path $InstallRoot 'Arvectum Proxy Launcher.exe') + '" --start'
function Get-RunValue([string]$Name) { return $script:recoveryValue }
function Remove-ItemProperty([string]$Path,[string]$Name,[string]$ErrorAction) {
    if ($Path -ne $RunPath -or $Name -ne $RecoveryRunName) { throw 'unexpected registry target' }
    $script:recoveryValue = $null
    Write-InstallLog 'FIXTURE stale Run removed'
}
function Get-CimInstance([string]$ClassName,[string]$Filter,[string]$ErrorAction) {
    if ($Filter -ne 'ProcessId=2147483646') { throw 'unexpected CIM query' }
    return $null
}
function Stop-OwnedProcess([string]$Exe) { $script:stopped=$true }
"""
            helper.write_text(source.replace(anchor, mocks+"\n"+anchor), encoding="utf-8-sig")
            def put(path, data):
                path.write_bytes(data)
                return hashlib.sha256(data).hexdigest()
            manifest = {
                "version": "0.2.17", "source_commit": "a"*40,
                "application_sha256": put(payload / exe.name, new),
                "upgrade_helper_sha256": hashlib.sha256(helper.read_bytes()).hexdigest(),
                "windivert_stack_enabled": True,
                "windivert_service_helper_sha256": put(payload/"windivert_service_helper.ps1", b"fixture"),
                "windivert_service_sha256": put(native/"ArvectumProxyWinDivertRoutingService.exe", b"service"),
                "windivert_dependency_manifest_sha256": put(native/"windivert-dependency.json", b"dependency"),
            }
            (native/"windivert-stack-build.json").write_text(json.dumps({
                "schema":"arvectum.proxy.windows-windivert-build.v1","version":"2.2.2",
                "source_commit":"a"*40,
                "service":{"filename":"ArvectumProxyWinDivertRoutingService.exe","sha256":manifest["windivert_service_sha256"]},
                "dependency_manifest_sha256":manifest["windivert_dependency_manifest_sha256"]
            }),encoding="utf-8")
            repair_source = root / "incoming-setup.exe"
            repair_source.write_bytes(b"new repair")
            incoming = json.dumps(manifest).encode()
            (payload/"build_manifest.json").write_bytes(incoming)
            if corrupt:
                (native/"windivert-dependency.json").write_bytes(b"corrupt")
            env = dict(os.environ, LOCALAPPDATA=str(local), APL_TEST_MODE=mode,
                       APL_TEST_ACTIVE="1" if active else "0",
                       APL_TEST_PREVIOUS_SHA=hashlib.sha256(old).hexdigest() if existing else "")
            ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            run = subprocess.run([str(ps),"-NoProfile","-File",str(helper),
                "-PayloadRoot",str(payload),"-InstallRoot",str(target),
                "-WinDivertPayloadRoot",str(native)]+
                (["-KeepRepairInstaller"] if cached else ["-RepairInstallerSource",str(repair_source)]),
                env=env,capture_output=True,timeout=30)
            log = (local/"Arvectum/ProxyLauncher/install.log").read_text(encoding="utf-8-sig")
            good = mode == "success" and not corrupt
            self.assertEqual(run.returncode, 0 if good else 1, log)
            intent = local/"Arvectum/ProxyLauncher/installer-handover-pending.json"
            if mode == "target-stop-fails":
                self.assertTrue(intent.exists(),log)
                recovery=intent.parent/"installer-handover-backup"
                self.assertEqual((recovery/"previous-build-manifest.json").read_bytes(),old_mf)
                self.assertEqual((recovery/"previous-repair.exe").read_bytes(),b"old repair")
                record=json.loads(intent.read_text(encoding="utf-8-sig"))
                self.assertEqual(record["previous_manifest_sha256"].lower(),hashlib.sha256(old_mf).hexdigest())
                self.assertEqual(record["previous_target_sha256"].lower(),hashlib.sha256(old).hexdigest())
                self.assertEqual(exe.read_bytes(), new, log)
                self.assertEqual(Path(str(exe)+".old").read_bytes(),old,log)
                self.assertEqual(mf.read_bytes(),incoming,log)
                self.assertIn("candidate EXE and recovery evidence retained",log)
                self.assertNotIn("FIXTURE restart previous-version recovery",log)
                retry = subprocess.run([str(ps),"-NoProfile","-File",str(helper),
                    "-PayloadRoot",str(payload),"-InstallRoot",str(target),"-PreflightOnly"],
                    env=env,capture_output=True,timeout=30)
                self.assertEqual(retry.returncode,1)
                self.assertIn("unresolved installer handover", (local/"Arvectum/ProxyLauncher/install.log").read_text(encoding="utf-8-sig"))
                self.assertEqual(Path(str(exe)+".old").read_bytes(),old)
                # Both advisory artifacts independently block the real uninstaller,
                # before any network/process/registry mutation.
                uninstaller = ROOT/"installer/uninstall_helper.ps1"
                for remove_intent in (False,True):
                    if remove_intent: intent.unlink()
                    result=subprocess.run([str(ps),"-NoProfile","-File",str(uninstaller),
                        "-InstallRoot",str(target)],env=env,capture_output=True,timeout=30)
                    self.assertEqual(result.returncode,1)
                    self.assertIn("uninstall blocked until verified recovery",
                        (local/"Arvectum/ProxyLauncher/install.log").read_text(encoding="utf-8-sig"))
                    self.assertEqual((recovery/"previous-repair.exe").read_bytes(),b"old repair")
                return
            self.assertEqual(exe.exists(), existing or good, log)
            self.assertEqual(mf.exists(), existing or good, log)
            if exe.exists():
                self.assertEqual(exe.read_bytes(), new if good else old, log)
                self.assertEqual(mf.read_bytes(), incoming if good else old_mf, log)
            self.assertEqual(repair.exists(), existing or good, log)
            if repair.exists():
                self.assertEqual(repair.read_bytes(), b"new repair" if good and not cached else b"old repair", log)
            for suffix in (".installing",".old"):
                self.assertFalse(Path(str(exe)+suffix).exists(),log)
            if mode == "stop-fails" or corrupt:
                self.assertNotIn("FIXTURE native invocation",log)
            if mode == "legacy-layout":
                self.assertNotIn("FIXTURE previous rollback",log)
                self.assertNotIn("FIXTURE native invocation",log)
                self.assertFalse(intent.exists(),log)
                self.assertFalse((intent.parent/"installer-handover-backup").exists(),log)
                preflight=subprocess.run([str(ps),"-NoProfile","-File",str(helper),
                    "-PayloadRoot",str(payload),"-InstallRoot",str(target),"-PreflightOnly"],
                    env=env,capture_output=True,timeout=30)
                self.assertEqual(preflight.returncode,1)
                self.assertIn("in-place install refused",log)
                self.assertEqual(exe.read_bytes(),old)
                self.assertEqual(mf.read_bytes(),old_mf)
                self.assertEqual(repair.read_bytes(),b"old repair")
            if mode == "native-fails":
                self.assertIn("application replacement not started; previous executable preserved",log)
                self.assertNotIn("FIXTURE stop incoming",log)
            if active and mode in ("native-fails","restart-fails-same"):
                self.assertIn("FIXTURE restart previous-version recovery",log)
            if mode == "stop-fails":
                self.assertNotIn("FIXTURE restart",log)
            if mode in ("restart-fails","restart-fails-same"):
                self.assertIn("FIXTURE stop incoming",log)
            if mode in ("restart-fails","native-changed","native-unknown"):
                self.assertTrue(intent.exists(),log)
                self.assertIn("native rollback not verified",log)
                self.assertNotIn("FIXTURE restart previous-version recovery",log)
            if mode.startswith("native-removed"):
                self.assertTrue(intent.exists(),log)
                self.assertTrue((intent.parent/"installer-handover-backup").exists(),log)
                if mode == "native-removed":
                    self.assertIn("ordinary proxy recovery admitted",log)
                    self.assertIn("FIXTURE restart previous-version recovery",log)
                else:
                    self.assertNotIn("FIXTURE restart previous-version recovery",log)
                    self.assertIn("native rollback not verified",log)
                if mode == "native-removed-exclusions":
                    self.assertEqual((intent.parent/"app_exclusions.json").read_text(),"{}")
                if mode == "native-removed-new-journal":
                    self.assertTrue((intent.parent/"windows_windivert_routing_ownership.json").exists())
            if good:
                self.assertFalse(intent.exists(),log)
                self.assertFalse((intent.parent/"installer-handover-backup").exists(),log)
                self.assertIn("native handover accepted",log)
                self.assertIn("transactional runtime handover committed",log)

    def test_legacy_layout_refuses_before_stop(self): self.run_case("legacy-layout",active=True)

    def test_active_rejection(self): self.run_case("native-fails",active=True)
    def test_inactive_rejection(self): self.run_case("native-fails")
    def test_fresh_rejection(self): self.run_case("native-fails",existing=False)
    def test_old_stop_failure(self): self.run_case("stop-fails",active=True)
    def test_dependency_failure(self): self.run_case("success",active=True,corrupt=True)
    def test_success(self): self.run_case("success",active=True)
    def test_restart_failure(self): self.run_case("restart-fails",active=True)

    def test_cached_repair(self): self.run_case("success",cached=True)
    def test_cached_repair_rejection(self): self.run_case("native-fails",cached=True)

    def test_cached_repair_with_real_stale_cleanup(self): self.run_case("success",cached=True,stale=True)

    def test_restart_failure_identical_native(self): self.run_case("restart-fails-same",active=True)
    def test_native_failure_changed_identity(self): self.run_case("native-changed",active=True)
    def test_native_failure_unknown_identity(self): self.run_case("native-unknown",active=True)

    def test_native_absence_allows_ordinary_proxy_recovery(self): self.run_case("native-removed",active=True)
    def test_native_absence_does_not_discard_exclusions(self): self.run_case("native-removed-exclusions",active=True)
    def test_native_absence_does_not_discard_new_journal(self): self.run_case("native-removed-new-journal",active=True)

    def test_unverified_target_stop_preserves_candidate(self): self.run_case("target-stop-fails",active=True)


    def test_restart_accepts_verified_child_after_successful_launcher_exit(self):
        with tempfile.TemporaryDirectory(prefix="apl-runtime-restart-") as td:
            root=Path(td)
            source=HELPER.read_text(encoding="utf-8-sig")
            def section(a,b):
                return source[source.index("function "+a):source.index("function "+b)]
            script=root/"restart.ps1"
            script.write_text(r"""
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$StateRoot=$env:APL_FIXTURE_ROOT
function Write-InstallLog([string]$Message) {}
function Start-Sleep([int]$Milliseconds) {}
function Start-Process([string]$FilePath,[string]$ArgumentList,[string]$WorkingDirectory,[switch]$PassThru) {
    $created=(Get-Date).ToFileTimeUtc()
    $script:workerCreated=[long]($created-($created % 10))
    $script:workerPath=$FilePath
    [ordered]@{pid=1234;created=$script:workerCreated+7;exe_path=$FilePath} |
        ConvertTo-Json | Set-Content -LiteralPath (Join-Path $StateRoot 'proxy_core.pid')
    foreach ($name in @('proxy_internet_backup.json','proxy_env_backup.json')) {
        Set-Content -LiteralPath (Join-Path $StateRoot $name) -Value '{}'
    }
    $parent=[pscustomobject]@{HasExited=$true;ExitCode=0;Id=2222}
    $parent | Add-Member ScriptMethod Refresh {}
    return $parent
}
function Get-CimInstance([string]$ClassName,[string]$Filter,[string]$ErrorAction) {
    if ($Filter -ne 'ProcessId=1234') { throw 'unexpected process query' }
    return [pscustomobject]@{ExecutablePath=$script:workerPath;CreationDate=[DateTime]::FromFileTimeUtc($script:workerCreated)}
}
"""+section("Test-ExactPath","Get-RecoveryBackups")+
                section("Get-RecoveryBackups","Get-OwnedProcesses")+
                section("Get-VerifiedRuntimePid","Stop-TargetRuntimeBestEffort")+r"""
$exe=Join-Path $StateRoot 'fixture.exe'
Set-Content -LiteralPath $exe -Value 'never executed'
Start-RuntimeAndVerify $exe 'fixture'
if ((Get-VerifiedRuntimePid $exe 0) -ne 1234) { throw 'child verification failed' }
if (Get-VerifiedRuntimePid $exe ($script:workerCreated+100)) { throw 'stale child accepted' }
$r=Get-Content -LiteralPath (Join-Path $StateRoot 'proxy_core.pid') -Raw | ConvertFrom-Json
$r.created=$script:workerCreated+10
$r | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $StateRoot 'proxy_core.pid')
if (Get-VerifiedRuntimePid $exe 0) { throw 'creation mismatch accepted' }
Write-Output 'RESTART PASS'
""",encoding="utf-8-sig")
            ps=Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result=subprocess.run([str(ps),"-NoProfile","-File",str(script)],
                env=dict(os.environ,APL_FIXTURE_ROOT=str(root)),capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn(b"RESTART PASS",result.stdout)
