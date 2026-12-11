import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "fly"))

os.environ.setdefault("ANTHROPIC_API_KEY", "sk-test-dummy")
_TEMP = tempfile.TemporaryDirectory()
os.environ.setdefault("SIMULACRUM_DB", str(Path(_TEMP.name) / "test.db"))

import app


class PublicLandingTests(unittest.TestCase):
    def test_anonymous_landing_explains_the_product_before_access(self):
        with TestClient(app.app) as client:
            page = client.get("/")
            self.assertEqual(page.status_code, 200)
            self.assertIn('class="primary" href="#examples"', page.text)
            self.assertIn("Illustrative architecture review", page.text)
            self.assertIn('href="/sign-in"', page.text)
            self.assertNotIn("<form", page.text)
            self.assertEqual(client.get("/static/landing/landing.css").status_code, 200)

    def test_existing_chat_and_simulator_access(self):
        with TestClient(app.app, follow_redirects=False) as client:
            for path in ("/chat-ui", "/simulator"):
                response = client.get(path)
                self.assertEqual(response.status_code, 307)
                self.assertEqual(response.headers["location"], "/sign-in")
            with patch.object(app, "_current_user", return_value={"id": "test-user"}):
                response = client.get("/")
                self.assertEqual(response.status_code, 307)
                self.assertEqual(response.headers["location"], "/chat-ui")
