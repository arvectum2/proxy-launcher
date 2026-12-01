from pathlib import Path
import unittest


class WindowsInstallerWdacInvocationTests(unittest.TestCase):
    def test_inno_maintenance_helpers_are_not_launched_with_powershell_file_mode(self) -> None:
        installer = Path("installer/ArvectumProxyLauncher.iss").read_text(encoding="utf-8")

        exec_lines = [
            line.strip()
            for line in installer.splitlines()
            if "Result := Exec(PowerShell" in line
        ]

        self.assertEqual(len(exec_lines), 2, exec_lines)
        self.assertTrue(
            all(" -File " not in line for line in exec_lines),
            exec_lines,
        )

        embedded = installer[
            installer.index("function RunEmbeddedHelper"):
            installer.index("procedure PrepareWinDivertTempPayload")
        ]
        self.assertIn("-ExecutionPolicy Bypass", embedded)
        self.assertIn("HelperPath", embedded)
        self.assertNotIn(" -File ", embedded)

        helper = Path("installer/upgrade_helper.ps1").read_text(encoding="utf-8")
        windivert = helper[helper.index("function Invoke-WinDivertHandover"):
                          helper.index("function Start-RuntimeAndVerify")]
        self.assertIn("$policy = if ($signed) { 'AllSigned' } else { 'Bypass' }", windivert)
        self.assertIn("Assert-SignedWinDivertPayload $Manifest", windivert)
        self.assertIn(" -RequireSignedPayload", windivert)
        self.assertIn("Start-Process -FilePath $powershell", windivert)
        self.assertNotIn(" -File ", windivert)


if __name__ == "__main__":
    unittest.main()
