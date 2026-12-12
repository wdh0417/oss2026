import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from pydantic import ValidationError

from backend.app.database import connect, initialize_database
from backend.app.feature_flags import (
    get_experiment_variant,
    get_feature_flags,
)
from backend.app.schemas import ProjectCreate
from backend.app.services.script_generator import generate_script


class ProjectSchemaUnitTests(unittest.TestCase):
    def test_project_input_is_trimmed_before_use(self):
        project = ProjectCreate(
            topic="  커피 추출 ",
            target=" 초보자  ",
            tone="explanatory",
        )

        self.assertEqual(project.topic, "커피 추출")
        self.assertEqual(project.target, "초보자")

    def test_project_input_rejects_text_that_is_blank_after_trimming(self):
        with self.assertRaises(ValidationError):
            ProjectCreate(topic="   ", target="초보자", tone="humor")


class ScriptGeneratorUnitTests(unittest.TestCase):
    def test_script_contains_three_ordered_scenes_and_sanitized_hashtags(self):
        project = ProjectCreate(
            topic="커피 & 홈카페!",
            target="초보 바리스타",
            tone="explanatory",
        )

        script = generate_script(project)

        self.assertEqual(
            [scene.seconds for scene in script.scenes],
            ["0-3초", "3-15초", "15-20초"],
        )
        self.assertIn("쉽고 차분하게", script.core_message)
        self.assertEqual(
            script.hashtags,
            ["#커피홈카페", "#초보바리스타", "#숏폼"],
        )

    def test_script_uses_tone_specific_copy(self):
        expected_descriptions = {
            "humor": "가볍고 재치 있게",
            "explanatory": "쉽고 차분하게",
            "professional": "정확하고 전문적으로",
        }

        for tone, expected in expected_descriptions.items():
            with self.subTest(tone=tone):
                script = generate_script(
                    ProjectCreate(topic="주제", target="대상", tone=tone)
                )
                self.assertIn(expected, script.core_message)


class FeatureFlagUnitTests(unittest.TestCase):
    def test_targeted_flag_overrides_global_disable_but_exclusion_wins(self):
        target_user = UUID(int=1)
        excluded_user = UUID(int=2)
        environment = {
            "CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED": "false",
            "CLIPFORGE_FEATURE_SCRIPT_COPY_TARGET_USERS": str(target_user),
            "CLIPFORGE_FEATURE_SCRIPT_COPY_EXCLUDED_USERS": str(target_user),
            "CLIPFORGE_FEATURE_PROJECT_HISTORY_ENABLED": "false",
            "CLIPFORGE_FEATURE_PROJECT_HISTORY_TARGET_USERS": str(excluded_user),
        }

        with patch.dict(os.environ, environment, clear=True):
            target_flags = get_feature_flags(target_user)
            other_flags = get_feature_flags(excluded_user)

        self.assertFalse(target_flags["script_copy"])
        self.assertTrue(other_flags["project_history"])
        self.assertFalse(target_flags["project_history"])

    def test_experiment_assignment_is_stable_for_the_same_user(self):
        user_id = UUID(int=13)

        with patch.dict(
            os.environ,
            {"CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_SALT": "unit-test"},
            clear=True,
        ):
            first = get_experiment_variant(user_id)
            second = get_experiment_variant(user_id)

        self.assertEqual(first, second)


class DatabaseUnitTests(unittest.TestCase):
    def test_database_initialization_is_repeatable_and_creates_core_tables(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "nested" / "clipforge.db"

            initialize_database(database_path)
            initialize_database(database_path)

            with connect(database_path) as connection:
                tables = {
                    row["name"]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }

        self.assertTrue({"projects", "analytics_events"}.issubset(tables))


if __name__ == "__main__":
    unittest.main()
