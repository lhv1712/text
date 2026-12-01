import logging
import uuid

from sqlalchemy.orm import Session

from backend.ai.inference import generate_json_with_system
from backend.ai.prompts import (
    QUEST_GENERATOR_JSON_INSTRUCTION,
    QUEST_GENERATOR_SYSTEM,
    build_quest_gen_prompt,
)
from backend.database.models import Location, PlayerProfile, Quest
from backend.quests import engine as quest_engine

logger = logging.getLogger("ai.quests")


def _player_summary(db: Session, player_id: int) -> str:
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile or not profile.character:
        return "a traveler"
    char = profile.character
    return f"{char.name}, level {char.level} {char.background or ''}".strip()


def _nearby_locations(db: Session, limit: int = 5) -> list[Location]:
    return db.query(Location).order_by(Location.id.asc()).limit(limit).all()


def _fallback_draft(quest_type: str, nearby: list[Location]) -> dict:
    suffix = uuid.uuid4().hex[:6]
    target_id = nearby[0].id if nearby else None
    return {
        "name": f"Errand {suffix}",
        "quest_type": quest_type or "personal",
        "description": "A simple errand arises nearby.",
        "objectives": [
            {
                "objective_text": "Reach the nearby settlement",
                "objective_type": "reach_location",
                "target_id": target_id,
                "required_count": 1,
            }
        ],
        "prerequisites": [],
        "rewards": [{"type": "gold", "amount": 10}],
        "failure_conditions": [],
        "branches": [],
        "time_window": {},
    }


def generate_quest_draft(db: Session, player_id: int, quest_type: str) -> dict:
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise ValueError(f"Player {player_id} not found")

    nearby = _nearby_locations(db)
    existing_names = [q.name for q in db.query(Quest).all()]

    prompt = build_quest_gen_prompt(
        _player_summary(db, player_id),
        [loc.name for loc in nearby],
        existing_names,
        quest_type,
    )
    result = generate_json_with_system(
        QUEST_GENERATOR_SYSTEM, prompt + QUEST_GENERATOR_JSON_INSTRUCTION, 512
    )
    draft = result.get("json")

    if not isinstance(draft, dict) or not draft.get("name"):
        logger.warning("quest draft invalid for player=%s; using fallback", player_id)
        draft = _fallback_draft(quest_type, nearby)
        errors = []
    else:
        errors = quest_engine.validate_definition(db, draft)

    if errors:
        logger.info("quest draft rejected: %s", errors)
        draft = _fallback_draft(quest_type, nearby)
        errors = []

    return {
        "draft": draft,
        "valid": not errors,
        "errors": errors,
        "runtime": result.get("runtime"),
        "fallback": draft["name"].startswith("Errand "),
    }