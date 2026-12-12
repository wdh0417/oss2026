import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from backend.app.database import connect
from backend.app.feature_flags import (
    EXPERIMENT_VARIANTS,
    get_experiment_variant,
    get_feature_flags,
)
from backend.app.main import create_app


class FeatureFlagTests(unittest.TestCase):
    def test_feature_flags_support_global_target_and_excluded_users(self):
        target_user = UUID("00000000-0000-0000-0000-000000000001")
        excluded_user = UUID("00000000-0000-0000-0000-000000000002")
        other_user = UUID("00000000-0000-0000-0000-000000000003")
        environment = {
            "CLIPFORGE_FEATURE_PROJECT_HISTORY_ENABLED": "false",
            "CLIPFORGE_FEATURE_PROJECT_HISTORY_TARGET_USERS": str(target_user),
            "CLIPFORGE_FEATURE_SCRIPT_COPY_EXCLUDED_USERS": str(excluded_user),
        }

        with patch.dict(os.environ, environment, clear=True):
            target_flags = get_feature_flags(target_user)
            excluded_flags = get_feature_flags(excluded_user)
            other_flags = get_feature_flags(other_user)

        self.assertTrue(target_flags["project_history"])
        self.assertFalse(other_flags["project_history"])
        self.assertFalse(excluded_flags["script_copy"])
        self.assertTrue(other_flags["script_copy"])
        self.assertTrue(target_flags["professional_tone"])

    def test_invalid_feature_flag_environment_is_reported(self):
        with patch.dict(
            os.environ,
            {"CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED": "sometimes"},
            clear=True,
        ), self.assertRaisesRegex(ValueError, "must be 'true' or 'false'"):
            get_feature_flags(UUID(int=1))

    def test_experiment_assignment_is_stable_and_uses_both_variants(self):
        with patch.dict(
            os.environ,
            {"CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_SALT": "test-salt"},
            clear=True,
        ):
            user_id = UUID(int=1)
            first_assignment = get_experiment_variant(user_id)
            assignments = [
                get_experiment_variant(UUID(int=user_number))
                for user_number in range(1, 101)
            ]
            repeated_assignment = get_experiment_variant(user_id)

        self.assertEqual(first_assignment, repeated_assignment)
        self.assertEqual(set(assignments), set(EXPERIMENT_VARIANTS))

    def test_disabled_experiment_assigns_control_variant(self):
        with patch.dict(
            os.environ,
            {"CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_ENABLED": "false"},
            clear=True,
        ):
            variant = get_experiment_variant(UUID(int=1))

        self.assertEqual(variant, "classic")


class FeatureFlagsApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "feature-flags.db"
        self.client = TestClient(create_app(self.database_path))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp_dir.cleanup()

    def test_client_config_applies_targeting_and_stable_experiment_assignment(self):
        target_user = UUID("00000000-0000-0000-0000-000000000011")
        environment = {
            "CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED": "false",
            "CLIPFORGE_FEATURE_SCRIPT_COPY_TARGET_USERS": str(target_user),
        }
        headers = {"X-ClipForge-User-ID": str(target_user)}

        with patch.dict(os.environ, environment, clear=True):
            first = self.client.get("/api/client-config", headers=headers)
            second = self.client.get("/api/client-config", headers=headers)

        self.assertEqual(first.status_code, 200)
        self.assertTrue(first.json()["feature_flags"]["script_copy"])
        self.assertEqual(
            first.json()["experiments"],
            second.json()["experiments"],
        )
        self.assertIn(
            first.json()["experiments"]["script_result_layout"],
            EXPERIMENT_VARIANTS,
        )

    def test_event_tracking_is_idempotent_and_rejects_wrong_variant(self):
        user_id = UUID("00000000-0000-0000-0000-000000000021")
        headers = {"X-ClipForge-User-ID": str(user_id)}
        event_id = str(uuid4())

        with patch.dict(os.environ, {}, clear=True):
            config = self.client.get("/api/client-config", headers=headers).json()
            variant = config["experiments"]["script_result_layout"]
            payload = {
                "event_id": event_id,
                "experiment_name": "script_result_layout",
                "variant": variant,
                "event_type": "exposure",
            }
            first = self.client.post(
                "/api/analytics/events", json=payload, headers=headers
            )
            duplicate = self.client.post(
                "/api/analytics/events", json=payload, headers=headers
            )
            conflicting_payload = {**payload, "event_type": "conversion"}
            conflict = self.client.post(
                "/api/analytics/events",
                json=conflicting_payload,
                headers=headers,
            )
            wrong_variant = (
                "scene_first" if variant == "classic" else "classic"
            )
            rejected = self.client.post(
                "/api/analytics/events",
                json={**payload, "variant": wrong_variant},
                headers=headers,
            )

        self.assertEqual(first.status_code, 201)
        self.assertTrue(first.json()["created"])
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(duplicate.json()["created"])
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(rejected.status_code, 409)

        with connect(self.database_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) AS event_count FROM analytics_events"
            ).fetchone()["event_count"]
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()
