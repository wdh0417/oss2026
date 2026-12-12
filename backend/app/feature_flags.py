import hashlib
import os
from typing import Literal
from uuid import UUID

FEATURES = {
    "project_history": ("PROJECT_HISTORY", True),
    "script_copy": ("SCRIPT_COPY", True),
    "professional_tone": ("PROFESSIONAL_TONE", True),
}

EXPERIMENT_NAME = "script_result_layout"
ExperimentVariant = Literal["classic", "scene_first"]
EXPERIMENT_VARIANTS: tuple[ExperimentVariant, ...] = ("classic", "scene_first")
DEFAULT_EXPERIMENT_SALT = "clipforge-script-result-layout-v1"


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    normalized = value.strip().lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"{name} must be 'true' or 'false'.")
    return normalized == "true"


def _read_user_ids(name: str) -> set[str]:
    values = os.getenv(name, "")
    user_ids: set[str] = set()
    for value in values.split(","):
        candidate = value.strip()
        if not candidate:
            continue
        try:
            user_ids.add(str(UUID(candidate)))
        except ValueError as error:
            raise ValueError(f"{name} must contain comma-separated UUIDs.") from error
    return user_ids


def get_feature_flags(user_id: UUID) -> dict[str, bool]:
    normalized_user_id = str(user_id)
    flags: dict[str, bool] = {}

    for flag_name, (environment_suffix, default) in FEATURES.items():
        prefix = f"CLIPFORGE_FEATURE_{environment_suffix}"
        enabled = _read_bool(f"{prefix}_ENABLED", default)
        targets = _read_user_ids(f"{prefix}_TARGET_USERS")
        excluded = _read_user_ids(f"{prefix}_EXCLUDED_USERS")
        flags[flag_name] = normalized_user_id not in excluded and (
            enabled or normalized_user_id in targets
        )

    return flags


def get_experiment_variant(user_id: UUID) -> ExperimentVariant:
    enabled = _read_bool("CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_ENABLED", True)
    if not enabled:
        return EXPERIMENT_VARIANTS[0]

    salt = os.getenv(
        "CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_SALT",
        DEFAULT_EXPERIMENT_SALT,
    ).strip()
    if not salt:
        raise ValueError("CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_SALT must not be empty.")

    assignment_key = f"{EXPERIMENT_NAME}:{salt}:{user_id}".encode()
    bucket = int.from_bytes(hashlib.sha256(assignment_key).digest()[:8], "big") % len(
        EXPERIMENT_VARIANTS
    )
    return EXPERIMENT_VARIANTS[bucket]
