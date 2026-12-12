from collections.abc import Iterable, Mapping
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any

from backend.app.database import connect
from backend.app.feature_flags import EXPERIMENT_NAME, EXPERIMENT_VARIANTS


def _utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)  # noqa: UP017
    return value.astimezone(timezone.utc)  # noqa: UP017


def summarize_experiment_events(
    events: Iterable[Mapping[str, Any]],
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date.")

    exposed_at: dict[str, dict[str, datetime]] = {
        variant: {} for variant in EXPERIMENT_VARIANTS
    }
    conversions: dict[str, list[tuple[str, datetime]]] = {
        variant: [] for variant in EXPERIMENT_VARIANTS
    }
    start_at = datetime.combine(start_date, time.min, tzinfo=timezone.utc)  # noqa: UP017
    end_before = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,  # noqa: UP017
    )

    for event in events:
        created_at = _utc_datetime(datetime.fromisoformat(event["created_at"]))
        if not start_at <= created_at < end_before:
            continue

        variant = event["variant"]
        event_type = event["event_type"]
        if variant not in exposed_at:
            raise ValueError(f"Unknown experiment variant: {variant}")
        if event_type == "exposure":
            user_id = event["user_id"]
            previous_exposure = exposed_at[variant].get(user_id)
            if previous_exposure is None or created_at < previous_exposure:
                exposed_at[variant][user_id] = created_at
        elif event_type == "conversion":
            conversions[variant].append((event["user_id"], created_at))
        else:
            raise ValueError(f"Unknown experiment event type: {event_type}")

    variants: dict[str, dict[str, int | float | None]] = {}
    for variant in EXPERIMENT_VARIANTS:
        exposed_users = exposed_at[variant]
        converted_users = {
            user_id
            for user_id, converted_at in conversions[variant]
            if user_id in exposed_users and converted_at >= exposed_users[user_id]
        }
        rate = len(converted_users) / len(exposed_users) if exposed_users else None
        variants[variant] = {
            "exposed_users": len(exposed_users),
            "converted_users": len(converted_users),
            "conversion_rate": rate,
        }

    classic_rate = variants["classic"]["conversion_rate"]
    scene_first_rate = variants["scene_first"]["conversion_rate"]
    absolute_lift = (
        scene_first_rate - classic_rate
        if classic_rate is not None and scene_first_rate is not None
        else None
    )
    relative_lift = (
        absolute_lift / classic_rate
        if absolute_lift is not None and classic_rate
        else None
    )
    duration_days = (end_date - start_date).days + 1

    return {
        "experiment_name": EXPERIMENT_NAME,
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "duration_days": duration_days,
            "two_week_window": duration_days >= 14,
        },
        "variants": variants,
        "comparison": {
            "absolute_lift": absolute_lift,
            "relative_lift": relative_lift,
            "interpretation": "Descriptive user-level rates; not a significance test.",
        },
    }


def generate_experiment_report(
    database_path: Path,
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date.")

    start_at = datetime.combine(start_date, time.min, tzinfo=timezone.utc)  # noqa: UP017
    end_before = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,  # noqa: UP017
    )
    with connect(database_path) as connection:
        events = connection.execute(
            """
            SELECT user_id, variant, event_type, created_at
            FROM analytics_events
            WHERE experiment_name = ?
                AND created_at >= ?
                AND created_at < ?
            """,
            (
                EXPERIMENT_NAME,
                start_at.isoformat(),
                end_before.isoformat(),
            ),
        ).fetchall()
    return summarize_experiment_events(events, start_date, end_date)
