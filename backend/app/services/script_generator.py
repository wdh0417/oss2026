import re

from backend.app.schemas import ProjectCreate, Scene, ScriptDraft

TONE_DESCRIPTIONS = {
    "humor": "가볍고 재치 있게",
    "explanatory": "쉽고 차분하게",
    "professional": "정확하고 전문적으로",
}


def _hashtag_text(value: str) -> str:
    return re.sub(r"\W+", "", value, flags=re.UNICODE) or "숏폼"


def generate_script(project: ProjectCreate) -> ScriptDraft:
    tone_description = TONE_DESCRIPTIONS[project.tone]
    hook = f"{project.topic}, 아직도 어렵게 느껴지시나요?"
    core_message = (
        f"{project.target}을 위한 {project.topic} 핵심 내용을 "
        f"{tone_description} 정리해 드립니다."
    )
    cta = f"{project.topic}에 대한 더 많은 팁을 확인해 보세요."

    return ScriptDraft(
        hook=hook,
        core_message=core_message,
        cta=cta,
        scenes=[
            Scene(
                seconds="0-3초",
                caption=hook,
                visual="주제를 보여주는 짧은 오프닝 장면",
            ),
            Scene(
                seconds="3-15초",
                caption=core_message,
                visual="핵심 내용을 설명하는 장면 또는 B-roll",
            ),
            Scene(
                seconds="15-20초",
                caption=cta,
                visual="행동 유도 문구와 함께 마무리하는 장면",
            ),
        ],
        title=project.topic,
        description=f"{project.target}을 위한 {project.topic} 숏폼 초안입니다.",
        hashtags=[
            f"#{_hashtag_text(project.topic)}",
            f"#{_hashtag_text(project.target)}",
            "#숏폼",
        ],
    )
