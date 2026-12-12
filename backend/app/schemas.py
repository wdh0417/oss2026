from typing import Literal

from pydantic import BaseModel, Field, field_validator

Tone = Literal["humor", "explanatory", "professional"]


class ProjectCreate(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    target: str = Field(min_length=1, max_length=120)
    tone: Tone

    @field_validator("topic", "target")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be blank")
        return value


class Scene(BaseModel):
    seconds: str
    caption: str
    visual: str


class ScriptDraft(BaseModel):
    hook: str
    core_message: str
    cta: str
    scenes: list[Scene]
    title: str
    description: str
    hashtags: list[str]


class ProjectResponse(BaseModel):
    id: str
    topic: str
    target: str
    tone: Tone
    created_at: str
    updated_at: str
    script: ScriptDraft | None


class HealthResponse(BaseModel):
    status: Literal["ok"]
