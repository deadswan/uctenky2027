"""G04: samostatná zkouška poskytovatele Windows bez osobního certifikátu a sítě."""

import os
from pathlib import Path
import subprocess
import sys
import unittest


@unittest.skipUnless(sys.platform == "win32", "G04 vyžaduje Windows.")
class WindowsSigningTest(unittest.TestCase):
    def test_g04_signed_body_and_confirmation(self) -> None:
        powershell = (
            Path(os.environ["SystemRoot"])
            / "System32"
            / "WindowsPowerShell"
            / "v1.0"
            / "powershell.exe"
        )
        result = subprocess.run(
            [
                str(powershell),
                "-NoLogo",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "$ErrorActionPreference = 'Stop'; "
                "Add-Type -Path '.\\G04SignedXml.cs' "
                "-ReferencedAssemblies 'System.dll','System.Core.dll','System.Xml.dll','System.Security.dll'; "
                "[G04SignedXml]::Run()",
            ],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=45,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("G04 OK:", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
