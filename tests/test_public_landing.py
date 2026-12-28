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
    def test_anonymous_landing_temporarily_redirects_to_exemplar(self):
        with TestClient(app.app, follow_redirects=False) as client:
            response = client.get("/")
            self.assertEqual(response.status_code, 307)
            self.assertEqual(response.headers["location"], "https://exemplar.tools/simulacrum/")

    def test_sign_in_and_legal_pages_remain_local(self):
        with TestClient(app.app, follow_redirects=False) as client:
            sign_in = client.get("/sign-in")
            self.assertEqual(sign_in.status_code, 200)
            self.assertIn('action="/sign-in"', sign_in.text)
            for path in ("/privacy", "/terms"):
                self.assertEqual(client.get(path).status_code, 200)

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
