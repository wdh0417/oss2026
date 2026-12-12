import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app


class BackendApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_dir.name) / "clipforge.db"
        self.client = TestClient(create_app(database_path))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def test_project_creation_and_script_generation_are_persisted(self):
        created = self.client.post(
            "/api/projects",
            json={
                "topic": "  커피 추출  ",
                "target": "초보 바리스타",
                "tone": "explanatory",
            },
        )
        self.assertEqual(created.status_code, 201)
        project = created.json()
        self.assertEqual(project["topic"], "커피 추출")
        self.assertIsNone(project["script"])

        generated = self.client.post(f"/api/projects/{project['id']}/generate")
        self.assertEqual(generated.status_code, 200)
        script = generated.json()["script"]
        self.assertIn(project["topic"], script["hook"])
        self.assertEqual(len(script["scenes"]), 3)
        self.assertTrue(script["hashtags"])

        fetched = self.client.get(f"/api/projects/{project['id']}")
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["script"], script)
        self.assertEqual(len(self.client.get("/api/projects").json()), 1)

    def test_invalid_project_input_and_missing_project_are_rejected(self):
        invalid = self.client.post(
            "/api/projects",
            json={"topic": "   ", "target": "everyone", "tone": "casual"},
        )
        missing = self.client.get("/api/projects/does-not-exist")

        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(missing.status_code, 404)

    def test_swagger_ui_assets_are_served_locally(self):
        docs = self.client.get("/docs")
        script = self.client.get("/swagger-ui/swagger-ui-bundle.js")
        stylesheet = self.client.get("/swagger-ui/swagger-ui.css")
        openapi = self.client.get("/openapi.json")

        self.assertEqual(docs.status_code, 200)
        self.assertIn("/swagger-ui/swagger-ui-bundle.js", docs.text)
        self.assertNotIn("cdn.jsdelivr.net", docs.text)
        self.assertEqual(script.status_code, 200)
        self.assertEqual(stylesheet.status_code, 200)
        self.assertEqual(openapi.json()["openapi"], "3.0.3")

    def test_delete_removes_existing_project(self):
        created = self.client.post(
            "/api/projects",
            json={
                "topic": "홈카페",
                "target": "입문자",
                "tone": "humor",
            },
        )
        project_id = created.json()["id"]

        deleted = self.client.delete(f"/api/projects/{project_id}")

        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(f"/api/projects/{project_id}").status_code, 404)

    def test_cors_allows_configured_frontend_origin(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://wdh0417.github.io"}):
            client = TestClient(create_app(Path(self.temp_dir.name) / "cors.db"))

        response = client.options(
            "/api/projects",
            headers={
                "Origin": "https://wdh0417.github.io",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,x-clipforge-user-id",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "https://wdh0417.github.io",
        )
        self.assertIn(
            "x-clipforge-user-id",
            response.headers["access-control-allow-headers"].lower(),
        )

    def test_cors_does_not_allow_unconfigured_origin(self):
        with patch.dict(os.environ, {"CORS_ORIGINS": "https://wdh0417.github.io"}):
            client = TestClient(create_app(Path(self.temp_dir.name) / "cors.db"))

        response = client.options(
            "/api/projects",
            headers={
                "Origin": "https://attacker.example",
                "Access-Control-Request-Method": "POST",
            },
        )

        self.assertNotIn("access-control-allow-origin", response.headers)


if __name__ == "__main__":
    unittest.main()
