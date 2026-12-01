"""Exercise the read-only ACL classifier using in-memory security descriptors."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "tools/audit_windows_windivert_image_boundary.ps1"


@unittest.skipUnless(os.name == "nt", "Windows ACL fixtures")
class ImageBoundaryAuditTests(unittest.TestCase):
    def test_acl_classifier(self):
        source = AUDIT.read_text(encoding="utf-8-sig")
        start = source.index("function Get-WriteGrantFindings")
        end = source.index("function Inspect-ImagePath")
        with tempfile.TemporaryDirectory(prefix="apl-image-acl-fixture-") as td:
            script = Path(td) / "audit-fixture.ps1"
            script.write_text(source[start:end]+r"""
$ErrorActionPreference='Stop'
function Check([string]$Sddl,[bool]$Directory,[bool]$Ancestor,[string]$Expected) {
    $acl=New-Object Security.AccessControl.DirectorySecurity
    $acl.SetSecurityDescriptorSddlForm($Sddl)
    $actual=@(Get-WriteGrantFindings $acl $Directory $Ancestor)
    $kinds=(@($actual | ForEach-Object {$_.kind}) -join ',')
    if ($kinds -cne $Expected) { throw "Unexpected ACL classification: $kinds expected=$Expected" }
}
$prefix='O:BAG:SYD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)'
Check $prefix $true $false ''
Check ($prefix+'(A;;FR;;;BU)') $true $false ''
Check ($prefix+'(A;;FW;;;BU)') $false $false 'unexpected_write_allow'
Check ($prefix+'(A;;0x40;;;BU)') $true $true 'unexpected_write_allow'
Check ($prefix+'(A;OICIIO;FA;;;BU)') $true $true ''
Check ($prefix+'(A;;0x40000;;;BU)') $true $true 'unexpected_write_allow'
Check ($prefix+'(A;;0x2;;;BU)') $true $false 'unexpected_write_allow'
Check ($prefix.Replace('O:BA','O:BU')) $true $true 'unexpected_owner'
Check ($prefix+'(D;;FW;;;BU)') $false $false ''
Write-Output 'ACL CLASSIFIER 9/9 PASS'
""", encoding="utf-8-sig")
            powershell = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
            result = subprocess.run([str(powershell),"-NoProfile","-File",str(script)],
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"ACL CLASSIFIER 9/9 PASS", result.stdout)

    def test_audit_is_observational(self):
        source = AUDIT.read_text(encoding="utf-8-sig")
        for mutating in ("Set-Acl", "SetAccessControl(", "Stop-Service", "Start-Service",
                         "Remove-Item", "New-Item", "Set-ItemProperty", "New-Service"):
            self.assertNotIn(mutating, source)
        self.assertIn("not effective AccessCheck", source)
        self.assertIn("REVIEW_REQUIRED", source)
