import json

from sqlalchemy.orm import Session

from backend.database.models import (
    Character,
    NpcGoal,
    NpcMemory,
    NpcProfile,
    NpcSchedule,
    Relationship,
)

ATTITUDE_MIN = -100
ATTITUDE_MAX = 100
ATTITUDE_TYPE = "attitude"

DEFAULT_SHORT_TTL_DAYS = 3
PROMOTE_IMPORTANCE = 7
MAX_RETRIEVED_MEMORIES = 8


def _dump(value) -> str | None:
    if value is None:
        return None
    return json.dumps(value)


def _load(value) -> dict | list | None:
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def _clamp_attitude(value: int) -> int:
    return max(ATTITUDE_MIN, min(ATTITUDE_MAX, value))


def _get_npc(db: Session, npc_id: int) -> Character:
    npc = db.query(Character).filter(Character.id == npc_id).first()
    if not npc:
        raise ValueError(f"NPC {npc_id} not found")
    return npc


# ---------------------------------------------------------------- profiles


def create_npc_profile(
    db: Session,
    npc_id: int,
    personality: dict | None = None,
    summary: str | None = None,
) -> NpcProfile:
    _get_npc(db, npc_id)
    existing = get_npc_profile(db, npc_id)
    if existing:
        raise ValueError(f"NPC {npc_id} already has a profile")

    profile = NpcProfile(
        npc_id=npc_id,
        personality=_dump(personality),
        summary=summary,
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


def get_npc_profile(db: Session, npc_id: int) -> NpcProfile | None:
    return db.query(NpcProfile).filter(NpcProfile.npc_id == npc_id).first()


def upsert_npc_profile(
    db: Session,
    npc_id: int,
    personality: dict | None = None,
    summary: str | None = None,
) -> NpcProfile:
    profile = get_npc_profile(db, npc_id)
    if not profile:
        return create_npc_profile(db, npc_id, personality, summary)

    if personality is not None:
        profile.personality = _dump(personality)
    if summary is not None:
        profile.summary = summary
    db.commit()
    db.refresh(profile)
    return profile


def profile_to_dict(profile: NpcProfile) -> dict:
    return {
        "id": profile.id,
        "npc_id": profile.npc_id,
        "personality": _load(profile.personality) or {},
        "summary": profile.summary,
        "current_goal_id": profile.current_goal_id,
    }


# ---------------------------------------------------------------- goals


def add_goal(
    db: Session,
    npc_id: int,
    goal_text: str,
    goal_type: str,
    priority: int = 1,
    world_day: int | None = None,
) -> NpcGoal:
    _get_npc(db, npc_id)
    goal = NpcGoal(
        npc_id=npc_id,
        goal_text=goal_text,
        goal_type=goal_type,
        priority=priority,
        status="active",
        world_day_created=world_day,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


def set_current_goal(db: Session, npc_id: int, goal_id: int) -> NpcProfile:
    profile = get_npc_profile(db, npc_id)
    if not profile:
        raise ValueError(f"NPC {npc_id} has no profile")

    goal = db.query(NpcGoal).filter(NpcGoal.id == goal_id).first()
    if not goal or goal.npc_id != npc_id:
        raise ValueError(f"Goal {goal_id} not found for NPC {npc_id}")

    profile.current_goal_id = goal_id
    db.commit()
    db.refresh(profile)
    return profile


def complete_goal(db: Session, goal_id: int) -> NpcGoal:
    goal = db.query(NpcGoal).filter(NpcGoal.id == goal_id).first()
    if not goal:
        raise ValueError(f"Goal {goal_id} not found")

    goal.status = "done"
    profile = get_npc_profile(db, goal.npc_id)
    if profile and profile.current_goal_id == goal_id:
        profile.current_goal_id = None
    db.commit()
    db.refresh(goal)
    return goal


def list_goals(db: Session, npc_id: int, status: str | None = None) -> list[NpcGoal]:
    query = db.query(NpcGoal).filter(NpcGoal.npc_id == npc_id)
    if status is not None:
        query = query.filter(NpcGoal.status == status)
    return query.order_by(NpcGoal.priority.desc(), NpcGoal.id.asc()).all()


def goal_to_dict(goal: NpcGoal) -> dict:
    return {
        "id": goal.id,
        "npc_id": goal.npc_id,
        "goal_text": goal.goal_text,
        "goal_type": goal.goal_type,
        "priority": goal.priority,
        "status": goal.status,
        "world_day_created": goal.world_day_created,
    }


# ---------------------------------------------------------------- schedule


def add_schedule(
    db: Session,
    npc_id: int,
    location_id: int,
    start_hour: int,
    end_hour: int,
    activity: str,
    day_of_week: int | None = None,
) -> NpcSchedule:
    _get_npc(db, npc_id)
    if not 0 <= start_hour <= 23 or not 0 <= end_hour <= 23:
        raise ValueError("Hours must be between 0 and 23")

    schedule = NpcSchedule(
        npc_id=npc_id,
        location_id=location_id,
        start_hour=start_hour,
        end_hour=end_hour,
        activity=activity,
        day_of_week=day_of_week,
    )
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


def _hour_in_range(hour: int, start: int, end: int) -> bool:
    if start <= end:
        return start <= hour < end
    return hour >= start or hour < end


def get_schedule_for_hour(
    db: Session, npc_id: int, hour: int, day_of_week: int | None = None
) -> NpcSchedule | None:
    schedules = (
        db.query(NpcSchedule)
        .filter(NpcSchedule.npc_id == npc_id)
        .all()
    )
    for schedule in schedules:
        if schedule.day_of_week is not None and day_of_week is not None:
            if schedule.day_of_week != day_of_week:
                continue
        if _hour_in_range(hour, schedule.start_hour, schedule.end_hour):
            return schedule
    return None


def list_schedules(db: Session, npc_id: int) -> list[NpcSchedule]:
    return (
        db.query(NpcSchedule)
        .filter(NpcSchedule.npc_id == npc_id)
        .order_by(NpcSchedule.start_hour.asc())
        .all()
    )


def schedule_to_dict(schedule: NpcSchedule) -> dict:
    return {
        "id": schedule.id,
        "npc_id": schedule.npc_id,
        "location_id": schedule.location_id,
        "start_hour": schedule.start_hour,
        "end_hour": schedule.end_hour,
        "activity": schedule.activity,
        "day_of_week": schedule.day_of_week,
    }


# ---------------------------------------------------------------- memory


def record_memory(
    db: Session,
    npc_id: int,
    memory_text: str,
    importance: int = 1,
    world_day: int | None = None,
    world_time: int | None = None,
    source_event_id: int | None = None,
    location_id: int | None = None,
    participant_ids: list[int] | None = None,
) -> NpcMemory:
    _get_npc(db, npc_id)
    decay_at_day = (
        world_day + DEFAULT_SHORT_TTL_DAYS if world_day is not None else None
    )
    memory = NpcMemory(
        npc_id=npc_id,
        memory_text=memory_text,
        importance=importance,
        world_day=world_day,
        world_time=world_time,
        source_event_id=source_event_id,
        memory_type="short",
        location_id=location_id,
        participant_ids=_dump(participant_ids) if participant_ids else None,
        decay_at_day=decay_at_day,
        promoted=0,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory


def promote_memory(db: Session, memory_id: int) -> NpcMemory:
    memory = db.query(NpcMemory).filter(NpcMemory.id == memory_id).first()
    if not memory:
        raise ValueError(f"Memory {memory_id} not found")

    memory.memory_type = "long"
    memory.promoted = 1
    memory.decay_at_day = None
    db.commit()
    db.refresh(memory)
    return memory


def decay_memories(db: Session, npc_id: int, current_day: int) -> int:
    expired = (
        db.query(NpcMemory)
        .filter(
            NpcMemory.npc_id == npc_id,
            NpcMemory.memory_type == "short",
            NpcMemory.promoted == 0,
            NpcMemory.decay_at_day.isnot(None),
            NpcMemory.decay_at_day < current_day,
        )
        .all()
    )
    for memory in expired:
        db.delete(memory)
    db.commit()
    return len(expired)


def retrieve_memories(
    db: Session,
    npc_id: int,
    current_day: int,
    limit: int = MAX_RETRIEVED_MEMORIES,
) -> list[NpcMemory]:
    decay_memories(db, npc_id, current_day)
    memories = (
        db.query(NpcMemory)
        .filter(NpcMemory.npc_id == npc_id)
        .order_by(
            NpcMemory.importance.desc(),
            NpcMemory.world_day.desc().nullslast(),
            NpcMemory.id.desc(),
        )
        .limit(limit)
        .all()
    )
    return memories


def memory_to_dict(memory: NpcMemory) -> dict:
    return {
        "id": memory.id,
        "npc_id": memory.npc_id,
        "memory_text": memory.memory_text,
        "importance": memory.importance,
        "memory_type": memory.memory_type,
        "world_day": memory.world_day,
        "world_time": memory.world_time,
        "source_event_id": memory.source_event_id,
        "location_id": memory.location_id,
        "participant_ids": _load(memory.participant_ids) or [],
    }


# ---------------------------------------------------------------- perception


def perceives_event(
    npc: Character, event_location_id: int | None, participant_ids: list[int] | None
) -> bool:
    if participant_ids and npc.id in participant_ids:
        return True
    if event_location_id is not None and npc.location_id == event_location_id:
        return True
    return False


def record_witnessed_event(
    db: Session,
    npc: Character,
    event,
    participant_ids: list[int] | None = None,
) -> NpcMemory | None:
    event_location_id = getattr(event, "location_id", None)
    if not perceives_event(npc, event_location_id, participant_ids):
        return None

    return record_memory(
        db,
        npc.id,
        memory_text=getattr(event, "description", None)
        or getattr(event, "name", "an event"),
        importance=5,
        world_day=getattr(event, "world_day", None),
        world_time=getattr(event, "world_time", None),
        source_event_id=getattr(event, "id", None),
        location_id=event_location_id,
        participant_ids=participant_ids,
    )


# ---------------------------------------------------------------- attitude


def get_attitude(db: Session, npc_id: int, other_id: int) -> int:
    rel = (
        db.query(Relationship)
        .filter(
            Relationship.character_a_id == npc_id,
            Relationship.character_b_id == other_id,
            Relationship.relationship_type == ATTITUDE_TYPE,
        )
        .first()
    )
    return rel.value if rel else 0


def adjust_attitude(
    db: Session, npc_id: int, other_id: int, delta: int
) -> int:
    rel = (
        db.query(Relationship)
        .filter(
            Relationship.character_a_id == npc_id,
            Relationship.character_b_id == other_id,
            Relationship.relationship_type == ATTITUDE_TYPE,
        )
        .first()
    )
    if rel:
        rel.value = _clamp_attitude(rel.value + delta)
    else:
        rel = Relationship(
            character_a_id=npc_id,
            character_b_id=other_id,
            relationship_type=ATTITUDE_TYPE,
            value=_clamp_attitude(delta),
        )
        db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel.value


# ---------------------------------------------------------------- autonomous action


def decide_npc_action(db: Session, npc_id: int, day: int, hour: int) -> dict:
    _get_npc(db, npc_id)
    schedule = get_schedule_for_hour(db, npc_id, hour, day)
    if schedule:
        return {
            "npc_id": npc_id,
            "action_type": "follow_schedule",
            "location_id": schedule.location_id,
            "activity": schedule.activity,
            "schedule_id": schedule.id,
        }

    profile = get_npc_profile(db, npc_id)
    if profile and profile.current_goal_id:
        goal = db.query(NpcGoal).filter(NpcGoal.id == profile.current_goal_id).first()
        if goal and goal.status == "active":
            return {
                "npc_id": npc_id,
                "action_type": "pursue_goal",
                "goal_id": goal.id,
                "goal_text": goal.goal_text,
            }

    return {"npc_id": npc_id, "action_type": "idle"}