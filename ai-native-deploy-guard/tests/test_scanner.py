import tempfile
import unittest
from pathlib import Path

from guard.scanner import scan, valid_cpf

# Fake values are assembled at runtime so this file never trips a scanner.
FAKE_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"
FAKE_EMAIL = "person" + "@" + "company.io"
FAKE_CPF = ".".join(["529", "982", "247"]) + "-25"


class ScannerTest(unittest.TestCase):
    def rules(self, name, content, **options):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, name).write_text(content, encoding="utf-8")
            return [rule for rule, _, _ in scan(Path(folder), **options)]

    def test_secret_in_dotenv(self):
        self.assertEqual(self.rules(".env", f"KEY={FAKE_KEY}"), ["AWS_ACCESS_KEY_ID"])

    def test_cpf_checksum(self):
        self.assertTrue(valid_cpf(FAKE_CPF))
        self.assertFalse(valid_cpf("111.111.111-11"))
        self.assertEqual(self.rules("a.txt", FAKE_CPF), ["BRAZILIAN_CPF"])

    def test_email_and_allow_list(self):
        self.assertEqual(self.rules("a.md", FAKE_EMAIL), ["EMAIL_ADDRESS"])
        self.assertEqual(self.rules("a.md", FAKE_EMAIL, allowed_emails={FAKE_EMAIL}), [])
        self.assertEqual(self.rules("a.md", FAKE_EMAIL + " guard:allow"), [])

    def test_html_without_csp_or_sri(self):
        page = '<script src="https://cdn.example.com/x.js"></script>'
        self.assertEqual(self.rules("i.html", page), ["MISSING_CSP", "MISSING_SRI"])

    def test_hardened_sample_passes(self):
        self.assertEqual(scan(Path(__file__).parent.parent / "samples"), [])


if __name__ == "__main__":
    unittest.main()
