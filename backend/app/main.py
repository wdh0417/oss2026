import json
import os
import sqlite3
from collections.abc import Mapping
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import FastAPI, Header, HTTPException, Request, Response, status
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from swagger_ui_bundle import swagger_ui_path

from backend.app.database import connect, initialize_database
from backend.app.feature_flags import (
    EXPERIMENT_NAME,
    get_experiment_variant,
    get_feature_flags,
)
from backend.app.schemas import (
    ClientConfigResponse,
    ExperimentEventCreate,
    ExperimentEventResponse,
    HealthResponse,
    ProjectCreate,
    ProjectResponse,
    ScriptDraft,
)
from backend.app.services.script_generator import generate_script


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()  # noqa: UP017


def _project_from_row(row: sqlite3.Row | Mapping[str, Any]) -> ProjectResponse:
    script = ScriptDraft.model_validate_json(row["script_json"]) if row["script_json"] else None
    return ProjectResponse(
        id=row["id"],
        topic=row["topic"],
        target=row["target"],
        tone=row["tone"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        script=script,
    )


def create_app(database_path: Path | None = None) -> FastAPI:
    configured_path = database_path or Path(
        os.getenv("DATABASE_PATH", "data/clipforge.db")
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize_database(app.state.database_path)
        yield

    app = FastAPI(
        title="ClipForge AI API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None,
    )
    app.openapi_version = "3.0.3"
    app.state.database_path = configured_path

    cors_origins = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:8080,http://127.0.0.1:8080",
        ).split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "X-ClipForge-User-ID"],
    )

    app.mount(
        "/swagger-ui",
        StaticFiles(directory=swagger_ui_path),
        name="swagger-ui",
    )

    @app.get("/docs", include_in_schema=False)
    def swagger_ui():
        return get_swagger_ui_html(
            openapi_url=app.openapi_url,
            title=f"{app.title} - Swagger UI",
            swagger_js_url="/swagger-ui/swagger-ui-bundle.js",
            swagger_css_url="/swagger-ui/swagger-ui.css",
            swagger_favicon_url="/swagger-ui/favicon-32x32.png",
        )

    @app.get("/health", response_model=HealthResponse, tags=["health"])
    def health(request: Request) -> HealthResponse:
        with connect(request.app.state.database_path) as connection:
            connection.execute("SELECT 1")
        return HealthResponse(status="ok")

    @app.get(
        "/api/client-config",
        response_model=ClientConfigResponse,
        tags=["configuration"],
    )
    def client_config(
        user_id: Annotated[UUID, Header(alias="X-ClipForge-User-ID")],
    ) -> ClientConfigResponse:
        return ClientConfigResponse(
            feature_flags=get_feature_flags(user_id),
            experiments={EXPERIMENT_NAME: get_experiment_variant(user_id)},
        )

    @app.post(
        "/api/analytics/events",
        response_model=ExperimentEventResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["analytics"],
    )
    def record_experiment_event(
        event: ExperimentEventCreate,
        request: Request,
        response: Response,
        user_id: Annotated[UUID, Header(alias="X-ClipForge-User-ID")],
    ) -> ExperimentEventResponse:
        assigned_variant = get_experiment_variant(user_id)
        if event.variant != assigned_variant:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Submitted variant does not match the user's assignment.",
            )

        created_at = _utc_now()
        with connect(request.app.state.database_path) as connection:
            result = connection.execute(
                """
                INSERT INTO analytics_events
                    (event_id, user_id, experiment_name, variant, event_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(event_id) DO NOTHING
                """,
                (
                    str(event.event_id),
                    str(user_id),
                    event.experiment_name,
                    event.variant,
                    event.event_type,
                    created_at,
                ),
            )
            created = result.rowcount == 1
            if not created:
                existing = connection.execute(
                    """
                    SELECT user_id, experiment_name, variant, event_type
                    FROM analytics_events
                    WHERE event_id = ?
                    """,
                    (str(event.event_id),),
                ).fetchone()
                if existing is None or (
                    existing["user_id"],
                    existing["experiment_name"],
                    existing["variant"],
                    existing["event_type"],
                ) != (
                    str(user_id),
                    event.experiment_name,
                    event.variant,
                    event.event_type,
                ):
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Event ID has already been used for a different event.",
                    )
            connection.commit()

        response.status_code = (
            status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
        return ExperimentEventResponse(event_id=event.event_id, created=created)

    @app.post(
        "/api/projects",
        response_model=ProjectResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["projects"],
    )
    def create_project(
        project: ProjectCreate, request: Request
    ) -> ProjectResponse:
        now = _utc_now()
        project_id = str(uuid4())
        with connect(request.app.state.database_path) as connection:
            connection.execute(
                """
                INSERT INTO projects (id, topic, target, tone, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    project_id,
                    project.topic,
                    project.target,
                    project.tone,
                    now,
                    now,
                ),
            )
            connection.commit()
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        return _project_from_row(row)

    @app.get(
        "/api/projects",
        response_model=list[ProjectResponse],
        tags=["projects"],
    )
    def list_projects(request: Request) -> list[ProjectResponse]:
        with connect(request.app.state.database_path) as connection:
            rows = connection.execute(
                "SELECT * FROM projects ORDER BY created_at DESC, id"
            ).fetchall()
        return [_project_from_row(row) for row in rows]

    @app.get(
        "/api/projects/{project_id}",
        response_model=ProjectResponse,
        tags=["projects"],
    )
    def get_project(project_id: str, request: Request) -> ProjectResponse:
        with connect(request.app.state.database_path) as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Project not found")
        return _project_from_row(row)

    @app.post(
        "/api/projects/{project_id}/generate",
        response_model=ProjectResponse,
        tags=["scripts"],
    )
    def generate_project_script(
        project_id: str, request: Request
    ) -> ProjectResponse:
        with connect(request.app.state.database_path) as connection:
            row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Project not found")

            project = ProjectCreate(
                topic=row["topic"],
                target=row["target"],
                tone=row["tone"],
            )
            script = generate_script(project)
            updated_at = _utc_now()
            connection.execute(
                "UPDATE projects SET script_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(script.model_dump(), ensure_ascii=False), updated_at, project_id),
            )
            connection.commit()
            updated_row = connection.execute(
                "SELECT * FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
        return _project_from_row(updated_row)

    @app.delete(
        "/api/projects/{project_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["projects"],
    )
    def delete_project(project_id: str, request: Request) -> Response:
        with connect(request.app.state.database_path) as connection:
            result = connection.execute(
                "DELETE FROM projects WHERE id = ?", (project_id,)
            )
            connection.commit()
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Project not found")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return app


app = create_app()
