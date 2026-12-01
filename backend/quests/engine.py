import json

from sqlalchemy.orm import Session

from backend.database.models import (
    Character,
    CharacterAttribute,
    Location,
    PlayerInventory,
    PlayerProfile,
    Quest,
    QuestInstance,
    QuestObjective,
    WorldState,
)
from backend.engine.character import add_experience
from backend.engine.npc import adjust_attitude

VALID_OBJECTIVE_TYPES = {
    "reach_location",
    "talk",
    "kill",
    "collect",
    "survive",
    "flag",
}
VALID_PREREQ_TYPES = {
    "quest_completed",
    "level_min",
    "attribute_min",
    "faction_member",
    "item",
    "world_day_min",
    "flag",
}
VALID_REWARD_TYPES = {
    "gold",
    "experience",
    "item",
    "reputation",
    "relationship",
    "unlock_quest",
}
VALID_FAILURE_TYPES = {"deadline_day", "player_dead", "target_dead", "abandon"}

DEFAULT_OBJECTIVE_TYPE = "flag"


def _dump(value) -> str | None:
    if value is None:
        return None
    return json.dumps(value)


def _load(value):
    if value is None:
        return None
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return None


def _get_player(db: Session, player_id: int) -> PlayerProfile:
    profile = db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    if not profile:
        raise ValueError(f"Player {player_id} not found")
    return profile


def _set_flag(db: Session, key: str, value: str) -> None:
    row = db.query(WorldState).filter(WorldState.key == key).first()
    if row:
        row.value = value
    else:
        db.add(WorldState(key=key, value=value))


def _has_flag(db: Session, key: str) -> bool:
    row = db.query(WorldState).filter(WorldState.key == key).first()
    return row is not None and row.value not in (None, "", "0", "false")


# ---------------------------------------------------------------- validation


def validate_definition(db: Session, data: dict) -> list[str]:
    errors: list[str] = []
    name = (data.get("name") or "").strip()
    if not name:
        errors.append("name is required")
    else:
        dup = db.query(Quest).filter(Quest.name == name).first()
        if dup:
            errors.append(f"duplicate quest name: {name}")

    quest_type = (data.get("quest_type") or "").strip()
    if not quest_type:
        errors.append("quest_type is required")

    objectives = data.get("objectives") or []
    if not isinstance(objectives, list) or not objectives:
        errors.append("at least one objective is required")
        objectives = []

    normalized = []
    for idx, obj in enumerate(objectives):
        if not isinstance(obj, dict):
            errors.append(f"objective[{idx}] must be an object")
            continue
        text = (obj.get("objective_text") or "").strip()
        if not text:
            errors.append(f"objective[{idx}] objective_text is required")
        otype = obj.get("objective_type") or DEFAULT_OBJECTIVE_TYPE
        if otype not in VALID_OBJECTIVE_TYPES:
            errors.append(f"objective[{idx}] invalid objective_type: {otype}")
        try:
            required = int(obj.get("required_count", 1))
        except (TypeError, ValueError):
            required = 0
        if required < 1:
            errors.append(f"objective[{idx}] required_count must be >= 1")
        target_id = obj.get("target_id")
        if otype == "reach_location" and target_id is not None:
            if not db.query(Location).filter(Location.id == target_id).first():
                errors.append(f"objective[{idx}] target location {target_id} not found")
        if otype in ("talk", "kill") and target_id is not None:
            if not db.query(Character).filter(Character.id == target_id).first():
                errors.append(f"objective[{idx}] target character {target_id} not found")
        normalized.append((otype, target_id, text))

    if quest_type and normalized:
        for existing in db.query(Quest).filter(Quest.quest_type == quest_type).all():
            existing_objs = _load(existing.objectives) or []
            existing_set = sorted(
                (o.get("objective_type"), o.get("target_id"), o.get("objective_text"))
                for o in existing_objs
                if isinstance(o, dict)
            )
            if existing_set == sorted(normalized):
                errors.append("duplicate quest: same type and objective set")
                break

    for idx, pre in enumerate(data.get("prerequisites") or []):
        if not isinstance(pre, dict) or pre.get("type") not in VALID_PREREQ_TYPES:
            errors.append(f"prerequisite[{idx}] invalid type")
        elif pre.get("type") != "level_min" and pre.get("key") is None:
            errors.append(f"prerequisite[{idx}] missing key")

    for idx, rew in enumerate(data.get("rewards") or []):
        if not isinstance(rew, dict) or rew.get("type") not in VALID_REWARD_TYPES:
            errors.append(f"reward[{idx}] invalid type")

    for idx, fail in enumerate(data.get("failure_conditions") or []):
        if fail not in VALID_FAILURE_TYPES:
            errors.append(f"failure_condition[{idx}] invalid: {fail}")

    return errors


# ---------------------------------------------------------------- definitions


def create_quest(
    db: Session,
    name: str,
    description: str | None,
    quest_type: str,
    objectives: list[dict],
    prerequisites: list[dict] | None = None,
    rewards: list[dict] | None = None,
    failure_conditions: list[str] | None = None,
    branches: list[dict] | None = None,
    time_window: dict | None = None,
) -> Quest:
    data = {
        "name": name,
        "quest_type": quest_type,
        "objectives": objectives,
        "prerequisites": prerequisites or [],
        "rewards": rewards or [],
        "failure_conditions": failure_conditions or [],
        "branches": branches or [],
        "time_window": time_window or {},
    }
    errors = validate_definition(db, data)
    if errors:
        raise ValueError("; ".join(errors))

    quest = Quest(
        name=name,
        description=description,
        quest_type=quest_type,
        is_active=1,
        objectives=_dump(objectives),
        prerequisites=_dump(prerequisites or []),
        rewards=_dump(rewards or []),
        failure_conditions=_dump(failure_conditions or []),
        branches=_dump(branches or []),
        time_window=_dump(time_window or {}),
    )
    db.add(quest)
    db.commit()
    db.refresh(quest)
    return quest


def get_quest(db: Session, quest_id: int) -> Quest:
    quest = db.query(Quest).filter(Quest.id == quest_id).first()
    if not quest:
        raise ValueError(f"Quest {quest_id} not found")
    return quest


def list_quests(
    db: Session, quest_type: str | None = None, active_only: bool = True
) -> list[Quest]:
    query = db.query(Quest)
    if quest_type is not None:
        query = query.filter(Quest.quest_type == quest_type)
    if active_only:
        query = query.filter(Quest.is_active == 1)
    return query.order_by(Quest.id.asc()).all()


def quest_to_dict(quest: Quest) -> dict:
    return {
        "id": quest.id,
        "name": quest.name,
        "description": quest.description,
        "quest_type": quest.quest_type,
        "is_active": quest.is_active,
        "objectives": _load(quest.objectives) or [],
        "prerequisites": _load(quest.prerequisites) or [],
        "rewards": _load(quest.rewards) or [],
        "failure_conditions": _load(quest.failure_conditions) or [],
        "branches": _load(quest.branches) or [],
        "time_window": _load(quest.time_window) or {},
    }


# ---------------------------------------------------------------- prerequisites


def check_prerequisites(
    db: Session, player_id: int, prerequisites: list[dict] | None, world_day: int
) -> tuple[bool, list[str]]:
    profile = _get_player(db, player_id)
    character = profile.character
    reasons: list[str] = []
    for pre in prerequisites or []:
        ptype = pre.get("type")
        if ptype == "quest_completed":
            qid = pre.get("key")
            done = (
                db.query(QuestInstance)
                .filter(
                    QuestInstance.player_id == player_id,
                    QuestInstance.quest_id == qid,
                    QuestInstance.status == "completed",
                )
                .first()
            )
            if not done:
                reasons.append(f"quest {qid} not completed")
        elif ptype == "level_min":
            if character.level < int(pre.get("value", 0)):
                reasons.append(f"level {character.level} < {pre.get('value')}")
        elif ptype == "attribute_min":
            attr = (
                db.query(CharacterAttribute)
                .filter(
                    CharacterAttribute.character_id == character.id,
                    CharacterAttribute.attribute_name == pre.get("key"),
                )
                .first()
            )
            if not attr or attr.value < int(pre.get("value", 0)):
                reasons.append(f"attribute {pre.get('key')} < {pre.get('value')}")
        elif ptype == "faction_member":
            if character.faction_id != pre.get("key"):
                reasons.append("faction membership not met")
        elif ptype == "item":
            item = (
                db.query(PlayerInventory)
                .filter(
                    PlayerInventory.player_id == player_id,
                    PlayerInventory.item_name == pre.get("key"),
                )
                .first()
            )
            if not item or item.quantity < int(pre.get("value", 1)):
                reasons.append(f"item {pre.get('key')} not enough")
        elif ptype == "world_day_min":
            if world_day < int(pre.get("value", 0)):
                reasons.append(f"world_day {world_day} < {pre.get('value')}")
        elif ptype == "flag":
            if not _has_flag(db, f"flag:{pre.get('key')}"):
                reasons.append(f"flag {pre.get('key')} not set")
    return (len(reasons) == 0, reasons)


def _time_window_ok(time_window: dict | None, world_day: int) -> tuple[bool, str]:
    tw = time_window or {}
    start = tw.get("available_from")
    end = tw.get("available_to")
    if start is not None and world_day < int(start):
        return (False, f"available from day {start}")
    if end is not None and world_day > int(end):
        return (False, f"available until day {end}")
    return (True, "")


def list_available(db: Session, player_id: int, world_day: int) -> list[dict]:
    _get_player(db, player_id)
    result = []
    for quest in list_quests(db, active_only=True):
        active = (
            db.query(QuestInstance)
            .filter(
                QuestInstance.player_id == player_id,
                QuestInstance.quest_id == quest.id,
                QuestInstance.status == "active",
            )
            .first()
        )
        if active:
            continue
        ok, _ = check_prerequisites(db, player_id, _load(quest.prerequisites), world_day)
        if not ok:
            continue
        tw_ok, _ = _time_window_ok(_load(quest.time_window), world_day)
        if not tw_ok:
            continue
        result.append(quest_to_dict(quest))
    return result


# ---------------------------------------------------------------- instances


def accept_quest(db: Session, player_id: int, quest_id: int, world_day: int) -> QuestInstance:
    _get_player(db, player_id)
    quest = get_quest(db, quest_id)
    if not quest.is_active:
        raise ValueError("quest is not active")

    existing = (
        db.query(QuestInstance)
        .filter(
            QuestInstance.player_id == player_id,
            QuestInstance.quest_id == quest_id,
            QuestInstance.status == "active",
        )
        .first()
    )
    if existing:
        raise ValueError("quest already active")

    ok, reasons = check_prerequisites(
        db, player_id, _load(quest.prerequisites), world_day
    )
    if not ok:
        raise ValueError("prerequisites not met: " + "; ".join(reasons))

    tw_ok, why = _time_window_ok(_load(quest.time_window), world_day)
    if not tw_ok:
        raise ValueError(f"quest not available: {why}")

    instance = QuestInstance(
        quest_id=quest_id,
        player_id=player_id,
        status="active",
        world_day_started=world_day,
    )
    db.add(instance)
    db.flush()

    for idx, obj in enumerate(_load(quest.objectives) or []):
        db.add(
            QuestObjective(
                quest_instance_id=instance.id,
                objective_text=obj.get("objective_text", ""),
                objective_order=obj.get("objective_order", idx),
                objective_type=obj.get("objective_type") or DEFAULT_OBJECTIVE_TYPE,
                target_id=obj.get("target_id"),
                required_count=int(obj.get("required_count", 1)),
                current_count=0,
                objective_group=obj.get("objective_group"),
            )
        )
    db.commit()
    db.refresh(instance)
    return instance


def get_instance(db: Session, instance_id: int) -> QuestInstance:
    instance = db.query(QuestInstance).filter(QuestInstance.id == instance_id).first()
    if not instance:
        raise ValueError(f"Quest instance {instance_id} not found")
    return instance


def list_instances(
    db: Session, player_id: int, status: str | None = None
) -> list[QuestInstance]:
    query = db.query(QuestInstance).filter(QuestInstance.player_id == player_id)
    if status is not None:
        query = query.filter(QuestInstance.status == status)
    return query.order_by(QuestInstance.id.desc()).all()


def objective_to_dict(obj: QuestObjective) -> dict:
    return {
        "id": obj.id,
        "quest_instance_id": obj.quest_instance_id,
        "objective_text": obj.objective_text,
        "is_completed": obj.is_completed,
        "objective_order": obj.objective_order,
        "objective_type": obj.objective_type,
        "target_id": obj.target_id,
        "required_count": obj.required_count,
        "current_count": obj.current_count,
        "objective_group": obj.objective_group,
    }


def instance_to_dict(instance: QuestInstance) -> dict:
    return {
        "id": instance.id,
        "quest_id": instance.quest_id,
        "player_id": instance.player_id,
        "status": instance.status,
        "world_day_started": instance.world_day_started,
        "world_day_completed": instance.world_day_completed,
        "objectives": [objective_to_dict(o) for o in instance.objectives],
    }


# ---------------------------------------------------------------- progress


def _objectives_satisfied(objectives: list[QuestObjective]) -> bool:
    standalone = [o for o in objectives if not o.objective_group]
    groups = {o.objective_group for o in objectives if o.objective_group}
    if not all(o.is_completed for o in standalone):
        return False
    for group in groups:
        if not any(o.is_completed for o in objectives if o.objective_group == group):
            return False
    return True


def _apply_branches(db: Session, instance: QuestInstance, objective: QuestObjective) -> None:
    branches = _load(instance.quest.branches) or []
    for branch in branches:
        if branch.get("objective_order") != objective.objective_order:
            continue
        for flag_key, flag_val in (branch.get("set_flags") or {}).items():
            _set_flag(db, f"flag:{flag_key}", str(flag_val))
        next_quest_id = branch.get("next_quest_id")
        if next_quest_id is not None:
            _set_flag(db, f"unlock:{next_quest_id}", "1")


def progress_objective(
    db: Session, instance_id: int, objective_id: int, delta: int, world_day: int
) -> QuestObjective:
    instance = get_instance(db, instance_id)
    if instance.status != "active":
        raise ValueError("quest instance is not active")
    if delta <= 0:
        raise ValueError("delta must be positive")

    objective = (
        db.query(QuestObjective)
        .filter(
            QuestObjective.id == objective_id,
            QuestObjective.quest_instance_id == instance_id,
        )
        .first()
    )
    if not objective:
        raise ValueError(f"Objective {objective_id} not found in instance {instance_id}")

    objective.current_count = min(objective.required_count, objective.current_count + delta)
    if objective.current_count >= objective.required_count:
        objective.is_completed = 1
        _apply_branches(db, instance, objective)

    db.commit()
    db.refresh(objective)
    return objective


# ---------------------------------------------------------------- rewards


def _apply_rewards(db: Session, player_id: int, rewards: list[dict] | None) -> None:
    profile = _get_player(db, player_id)
    character = profile.character
    for rew in rewards or []:
        rtype = rew.get("type")
        if rtype == "gold":
            profile.gold += int(rew.get("amount", 0))
        elif rtype == "experience":
            add_experience(db, character.id, int(rew.get("amount", 0)))
        elif rtype == "item":
            item = (
                db.query(PlayerInventory)
                .filter(
                    PlayerInventory.player_id == player_id,
                    PlayerInventory.item_name == rew.get("name"),
                )
                .first()
            )
            if item:
                item.quantity += int(rew.get("count", 1))
            else:
                db.add(
                    PlayerInventory(
                        player_id=player_id,
                        item_name=rew.get("name"),
                        quantity=int(rew.get("count", 1)),
                    )
                )
        elif rtype == "reputation":
            character.reputation += int(rew.get("amount", 0))
        elif rtype == "relationship":
            adjust_attitude(
                db, int(rew.get("npc_id")), character.id, int(rew.get("delta", 0))
            )
        elif rtype == "unlock_quest":
            _set_flag(db, f"unlock:{rew.get('quest_id')}", "1")


# ---------------------------------------------------------------- lifecycle


def complete_quest(db: Session, instance_id: int, world_day: int) -> dict:
    instance = get_instance(db, instance_id)
    if instance.status != "active":
        raise ValueError("quest instance is not active")
    if not _objectives_satisfied(list(instance.objectives)):
        raise ValueError("objectives not satisfied")

    instance.status = "completed"
    instance.world_day_completed = world_day
    _apply_rewards(db, instance.player_id, _load(instance.quest.rewards))
    db.commit()
    db.refresh(instance)
    return instance_to_dict(instance)


def fail_quest(db: Session, instance_id: int, reason: str, world_day: int) -> QuestInstance:
    instance = get_instance(db, instance_id)
    if instance.status != "active":
        raise ValueError("quest instance is not active")
    instance.status = "failed"
    instance.world_day_completed = world_day
    db.commit()
    db.refresh(instance)
    return instance


def abandon_quest(db: Session, instance_id: int, world_day: int) -> QuestInstance:
    instance = get_instance(db, instance_id)
    if instance.status != "active":
        raise ValueError("quest instance is not active")
    instance.status = "abandoned"
    instance.world_day_completed = world_day
    db.commit()
    db.refresh(instance)
    return instance


def evaluate_failure(db: Session, instance: QuestInstance, world_day: int) -> bool:
    if instance.status != "active":
        return False
    conditions = _load(instance.quest.failure_conditions) or []
    time_window = _load(instance.quest.time_window) or {}

    if "deadline_day" in conditions:
        deadline = time_window.get("deadline_day")
        if deadline is not None and world_day > int(deadline):
            fail_quest(db, instance.id, "deadline passed", world_day)
            return True

    if "player_dead" in conditions:
        profile = _get_player(db, instance.player_id)
        if profile.character and profile.character.is_alive == 0:
            fail_quest(db, instance.id, "player dead", world_day)
            return True

    if "target_dead" in conditions:
        for obj in instance.objectives:
            if obj.target_id is None:
                continue
            target = db.query(Character).filter(Character.id == obj.target_id).first()
            if target and target.is_alive == 0:
                fail_quest(db, instance.id, "target dead", world_day)
                return True

    return False