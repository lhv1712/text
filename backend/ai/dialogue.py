import logging

from sqlalchemy.orm import Session

from backend.ai.inference import generate_json_with_system
from backend.ai.prompts import (
    NPC_DIALOGUE_JSON_INSTRUCTION,
    NPC_DIALOGUE_SYSTEM,
    build_dialogue_prompt,
)
from backend.database.models import Character, PlayerProfile
from backend.engine import npc as npc_engine

logger = logging.getLogger("ai.dialogue")


def _clamp_delta(value) -> int:
    try:
        delta = int(value)
    except (TypeError, ValueError):
        return 0
    return max(-50, min(50, delta))


def _player_day(db: Session, character_id: int) -> int:
    profile = (
        db.query(PlayerProfile)
        .filter(PlayerProfile.character_id == character_id)
        .first()
    )
    return profile.world_day if profile else 1


def _fallback_reply(attitude: int) -> str:
    if attitude >= 30:
        return "Greetings, friend. What brings you to me?"
    if attitude <= -30:
        return "What do you want? Speak quickly."
    return "Hrm. Say your piece."


def generate_dialogue(
    db: Session,
    npc_id: int,
    player_id: int,
    message: str,
    max_tokens: int = 256,
) -> dict:
    npc = db.query(Character).filter(Character.id == npc_id).first()
    if not npc:
        raise ValueError(f"NPC {npc_id} not found")

    player = db.query(Character).filter(Character.id == player_id).first()

    profile = npc_engine.get_npc_profile(db, npc_id)
    personality = npc_engine._load(profile.personality) if profile else None
    if not isinstance(personality, dict):
        personality = {}

    attitude = npc_engine.get_attitude(db, npc_id, player_id)
    day = _player_day(db, player_id)

    memories = npc_engine.retrieve_memories(db, npc_id, day)
    memory_dicts = [npc_engine.memory_to_dict(m) for m in memories]
    allowed_ids = {m["id"] for m in memory_dicts}

    prompt = build_dialogue_prompt(
        npc.name, personality, attitude, memory_dicts, message
    )
    result = generate_json_with_system(
        NPC_DIALOGUE_SYSTEM, prompt + NPC_DIALOGUE_JSON_INSTRUCTION, max_tokens
    )
    data = result.get("json")

    used_memories: list[int] = []
    delta = 0
    if isinstance(data, dict) and data.get("reply"):
        reply = str(data["reply"])
        raw_reveals = data.get("reveals") or []
        if isinstance(raw_reveals, list):
            used_memories = [rid for rid in raw_reveals if rid in allowed_ids]
        delta = _clamp_delta(data.get("attitude_delta", 0))
    else:
        logger.warning("dialogue JSON invalid for npc=%s; using fallback", npc_id)
        reply = _fallback_reply(attitude)

    new_attitude = attitude
    if delta:
        new_attitude = npc_engine.adjust_attitude(db, npc_id, player_id, delta)

    if player is not None and player.location_id is not None:
        npc_engine.record_memory(
            db,
            npc_id,
            memory_text=f"Spoke with {player.name}: {message}",
            importance=3,
            world_day=day,
            location_id=player.location_id,
            participant_ids=[npc_id, player_id],
        )

    return {
        "reply": reply,
        "attitude": new_attitude,
        "used_memories": used_memories,
        "runtime": result.get("runtime"),
    }