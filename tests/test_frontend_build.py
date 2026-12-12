import tempfile
import unittest
from pathlib import Path

from tools.build_frontend import build_frontend


class FrontendBuildTests(unittest.TestCase):
    def test_build_copies_frontend_and_injects_api_url(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "site"

            build_frontend("https://api.example.run.app/", output_dir)

            self.assertTrue((output_dir / "index.html").is_file())
            self.assertIn(
                'window.CLIPFORGE_API_BASE_URL = "https://api.example.run.app";',
                (output_dir / "config.js").read_text(encoding="utf-8"),
            )

    def test_build_rejects_non_absolute_api_url(self):
        with tempfile.TemporaryDirectory() as temp_dir, self.assertRaises(ValueError):
            build_frontend("//api.example.run.app", Path(temp_dir) / "site")


if __name__ == "__main__":
    unittest.main()
