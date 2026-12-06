import tempfile
import unittest
from pathlib import Path

from .credentials import read_api_key


class CredentialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / ".env.openrouter.local"

    def test_literal_file_and_environment_precedence(self):
        self.path.write_text('# local only\nOPENROUTER_API_KEY="fixture-file-token"\n')
        self.assertEqual(read_api_key(self.path, environ={}), "fixture-file-token")
        self.assertEqual(read_api_key(self.path, environ={"OPENROUTER_API_KEY": "fixture-env-token"}), "fixture-env-token")

    def test_rejects_duplicates_and_foreign_settings_without_disclosing_values(self):
        for body in (
            "OPENROUTER_API_KEY=fixture-secret\nOPENROUTER_API_KEY=second-secret\n",
            "MINIMAX_API_KEY=fixture-secret\n",
        ):
            self.path.write_text(body)
            with self.assertRaises(ValueError) as caught:
                read_api_key(self.path, environ={})
            self.assertNotIn("fixture-secret", str(caught.exception))
            self.assertNotIn("second-secret", str(caught.exception))

    def test_missing_and_malformed_settings_fail_closed(self):
        with self.assertRaises(ValueError):
            read_api_key(self.path, environ={})
        for value in ("", "replace-with-your-key", "YOUR_OPENROUTER_KEY", "bad token", "非ASCII", "$(never-execute)"):
            self.path.write_text("OPENROUTER_API_KEY=" + value + "\n")
            with self.assertRaises(ValueError):
                read_api_key(self.path, environ={})

    def test_does_not_fall_back_to_old_settings_file(self):
        (self.path.parent / ".env.local").write_text("OPENROUTER_API_KEY=old-fixture-token\n")
        with self.assertRaises(ValueError):
            read_api_key(self.path, environ={})


if __name__ == "__main__":
    unittest.main()
