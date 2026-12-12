import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import httpx
from pydantic import ValidationError

from backend.app.analytics import (
    generate_experiment_report,
    summarize_experiment_events,
)
from backend.app.database import (
    _PostgresConnection,
    connect,
    initialize_database,
)
from tools.evaluate_personas import (
    PERSONAS,
    PersonaFeedback,
    build_report,
    evaluate_persona,
    persona_user_id,
    present_script,
)


class ExperimentReportTests(unittest.TestCase):
    def test_summary_uses_unique_exposed_users_and_converters(self):
        events = [
            {
                "user_id": "a",
                "variant": "classic",
                "event_type": "exposure",
                "created_at": "2026-01-01T10:00:00+00:00",
            },
            {
                "user_id": "b",
                "variant": "classic",
                "event_type": "exposure",
                "created_at": "2026-01-02T10:00:00+00:00",
            },
            {
                "user_id": "b",
                "variant": "classic",
                "event_type": "conversion",
                "created_at": "2026-01-01T10:00:00+00:00",
            },
            {
                "user_id": "a",
                "variant": "classic",
                "event_type": "conversion",
                "created_at": "2026-01-03T10:00:00+00:00",
            },
            {
                "user_id": "a",
                "variant": "classic",
                "event_type": "conversion",
                "created_at": "2026-01-04T10:00:00+00:00",
            },
            {
                "user_id": "c",
                "variant": "scene_first",
                "event_type": "exposure",
                "created_at": "2026-01-01T10:00:00+00:00",
            },
            {
                "user_id": "d",
                "variant": "scene_first",
                "event_type": "exposure",
                "created_at": "2026-01-02T10:00:00+00:00",
            },
            {
                "user_id": "c",
                "variant": "scene_first",
                "event_type": "conversion",
                "created_at": "2026-01-03T10:00:00+00:00",
            },
            {
                "user_id": "d",
                "variant": "scene_first",
                "event_type": "conversion",
                "created_at": "2026-01-04T10:00:00+00:00",
            },
            {
                "user_id": "not-exposed",
                "variant": "scene_first",
                "event_type": "conversion",
                "created_at": "2026-01-04T10:00:00+00:00",
            },
            {
                "user_id": "outside",
                "variant": "classic",
                "event_type": "exposure",
                "created_at": "2026-02-01T10:00:00+00:00",
            },
        ]

        report = summarize_experiment_events(
            events, date(2026, 1, 1), date(2026, 1, 14)
        )

        self.assertEqual(report["variants"]["classic"]["exposed_users"], 2)
        self.assertEqual(report["variants"]["classic"]["converted_users"], 1)
        self.assertEqual(report["variants"]["scene_first"]["conversion_rate"], 1.0)
        self.assertAlmostEqual(report["comparison"]["absolute_lift"], 0.5)
        self.assertAlmostEqual(report["comparison"]["relative_lift"], 1.0)
        self.assertEqual(report["period"]["duration_days"], 14)
        self.assertTrue(report["period"]["two_week_window"])

    def test_empty_variant_samples_do_not_claim_a_conversion_rate(self):
        report = summarize_experiment_events([], date(2026, 1, 1), date(2026, 1, 2))

        self.assertIsNone(report["variants"]["classic"]["conversion_rate"])
        self.assertIsNone(report["comparison"]["absolute_lift"])
        self.assertFalse(report["period"]["two_week_window"])

    def test_report_reads_date_bounded_events_from_database(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "analytics.db"
            initialize_database(database_path)
            with connect(database_path) as connection:
                connection.execute(
                    """
                    INSERT INTO analytics_events
                        (event_id, user_id, experiment_name, variant, event_type, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "event-1",
                        "user-1",
                        "script_result_layout",
                        "classic",
                        "exposure",
                        "2026-01-01T10:00:00+00:00",
                    ),
                )
                connection.commit()

            report = generate_experiment_report(
                database_path, date(2026, 1, 1), date(2026, 1, 14)
            )

        self.assertEqual(report["variants"]["classic"]["exposed_users"], 1)

    def test_reversed_date_range_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_experiment_events([], date(2026, 1, 2), date(2026, 1, 1))


class PersonaEvaluationTests(unittest.TestCase):
    def test_persona_catalog_has_ten_distinct_profiles_and_scenarios(self):
        self.assertGreaterEqual(len(PERSONAS), 10)
        self.assertEqual(
            len({persona.persona_id for persona in PERSONAS}), len(PERSONAS)
        )
        self.assertEqual(len({persona.profile for persona in PERSONAS}), len(PERSONAS))
        self.assertEqual(len({persona.scenario for persona in PERSONAS}), len(PERSONAS))

    def test_persona_ids_are_stable_and_distinct(self):
        first = persona_user_id(PERSONAS[0].persona_id)
        repeated = persona_user_id(PERSONAS[0].persona_id)
        second = persona_user_id(PERSONAS[1].persona_id)

        self.assertEqual(first, repeated)
        self.assertNotEqual(first, second)

    def test_report_refuses_fewer_than_ten_personas(self):
        with self.assertRaisesRegex(ValueError, "At least ten"):
            build_report([])

    def test_script_presentation_matches_each_experiment_variant(self):
        script = {
            "hook": "hook",
            "core_message": "message",
            "scenes": [],
            "cta": "cta",
            "title": "title",
            "description": "description",
            "hashtags": ["#tag"],
        }

        classic = present_script(script, "classic")
        scene_first = present_script(script, "scene_first")

        self.assertEqual(
            [section["name"] for section in classic],
            [
                "hook",
                "core_message",
                "scenes",
                "cta",
                "title",
                "description",
                "hashtags",
            ],
        )
        self.assertEqual(
            [section["name"] for section in scene_first],
            [
                "hook",
                "scenes",
                "core_message",
                "cta",
                "title",
                "description",
                "hashtags",
            ],
        )

    def test_feedback_requires_valid_rating_and_actionable_comment(self):
        feedback = PersonaFeedback.model_validate_json(
            json.dumps(
                {
                    "rating": 4,
                    "scenario_met": True,
                    "would_use": True,
                    "issues": [],
                    "comment": "장면 구성이 이해하기 쉽습니다.",
                },
                ensure_ascii=False,
            )
        )
        self.assertEqual(feedback.rating, 4)

        with self.assertRaises(ValidationError):
            PersonaFeedback.model_validate(
                {
                    "rating": 6,
                    "scenario_met": True,
                    "would_use": True,
                    "issues": [],
                    "comment": "좋아요",
                }
            )

    def test_evaluation_calls_app_and_llm_without_recording_live_events(self):
        persona = PERSONAS[0]
        script = {
            "hook": "hook",
            "core_message": "message",
            "scenes": [],
            "cta": "cta",
            "title": "title",
            "description": "description",
            "hashtags": ["#tag"],
        }
        feedback_json = json.dumps(
            {
                "rating": 5,
                "scenario_met": True,
                "would_use": True,
                "issues": [],
                "comment": "초보자도 활용하기 쉽습니다.",
            },
            ensure_ascii=False,
        )
        backend_calls = []
        llm_paths = []

        def backend_handler(request):
            backend_calls.append((request.method, request.url.path))
            if request.url.path == "/api/client-config":
                return httpx.Response(
                    200,
                    json={
                        "feature_flags": {},
                        "experiments": {"script_result_layout": "scene_first"},
                    },
                )
            if request.url.path == "/api/projects":
                return httpx.Response(201, json={"id": "project-1"})
            if request.url.path.endswith("/generate"):
                return httpx.Response(200, json={"script": script})
            if request.method == "DELETE":
                return httpx.Response(204)
            return httpx.Response(404)

        def llm_handler(request):
            llm_paths.append(request.url.path)
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {"message": {"content": feedback_json}},
                    ],
                },
            )

        with (
            httpx.Client(
                base_url="http://backend.test",
                transport=httpx.MockTransport(backend_handler),
            ) as backend_client,
            httpx.Client(
                base_url="https://api.openai.com/v1",
                transport=httpx.MockTransport(llm_handler),
            ) as llm_client,
        ):
            result = evaluate_persona(
                persona,
                backend_client,
                llm_client,
                model="test-model",
                api_key="test-key",
            )

        self.assertEqual(result["feedback"]["rating"], 5)
        self.assertEqual(result["variant"], "scene_first")
        self.assertEqual(llm_paths, ["/v1/chat/completions"])
        self.assertNotIn(
            ("POST", "/api/analytics/events"),
            backend_calls,
        )
        self.assertIn(("DELETE", "/api/projects/project-1"), backend_calls)


class PostgresConnectionTests(unittest.TestCase):
    def test_connection_translates_placeholders_for_postgres(self):
        class FakeConnection:
            def __init__(self):
                self.query = None
                self.parameters = None

            def execute(self, query, parameters):
                self.query = query
                self.parameters = parameters
                return "cursor"

        raw_connection = FakeConnection()
        connection = _PostgresConnection(raw_connection)

        result = connection.execute(
            "SELECT * FROM projects WHERE id = ? AND tone = ?",
            ("project-1", "humor"),
        )

        self.assertEqual(result, "cursor")
        self.assertEqual(
            raw_connection.query,
            "SELECT * FROM projects WHERE id = %s AND tone = %s",
        )
        self.assertEqual(raw_connection.parameters, ("project-1", "humor"))

    def test_database_url_uses_postgres_driver_and_closes_connection(self):
        class FakeConnection:
            closed = False

            def execute(self, query, parameters=()):
                self.executed = (query, parameters)

            def close(self):
                self.closed = True

        raw_connection = FakeConnection()
        with (
            patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://user:pass@localhost/clipforge"},
            ),
            patch("psycopg.connect", return_value=raw_connection) as driver_connect,
            connect(Path("unused.db")) as connection,
        ):
            connection.execute("SELECT 1")

        driver_connect.assert_called_once()
        self.assertTrue(raw_connection.closed)
        self.assertEqual(raw_connection.executed, ("SELECT 1", ()))

    def test_postgres_initialization_uses_portable_schema_statements(self):
        class FakeConnection:
            def __init__(self):
                self.queries = []
                self.closed = False

            def execute(self, query, parameters=()):
                self.queries.append((query, parameters))

            def commit(self):
                pass

            def close(self):
                self.closed = True

        raw_connection = FakeConnection()
        with (
            patch.dict(
                os.environ,
                {"DATABASE_URL": "postgresql://user:pass@localhost/clipforge"},
            ),
            patch("psycopg.connect", return_value=raw_connection),
        ):
            initialize_database(Path("unused.db"))

        self.assertTrue(raw_connection.closed)
        self.assertTrue(
            any("CREATE TABLE" in query for query, _ in raw_connection.queries)
        )
        self.assertFalse(any("PRAGMA" in query for query, _ in raw_connection.queries))


if __name__ == "__main__":
    unittest.main()
