import math

from sqlalchemy.orm import Session

from backend.database.models import Location, PlayerProfile
from backend.world.roads import find_road

VEHICLE_SPEED = {
    "walking": 1.0,
    "horse": 3.0,
    "carriage": 2.0,
}

CONDITION_FACTOR = {
    "normal": 1.0,
    "rain": 1.5,
    "night": 1.2,
}

ROAD_TYPE_MULTIPLIER = {
    "main": 0.8,
    "secondary": 1.0,
    "trail": 1.5,
}

BASE_TIME = 60


def calc_duration(distance: int, road_type: str, vehicle: str, condition: str) -> int:
    speed = VEHICLE_SPEED.get(vehicle, 1.0)
    cond = CONDITION_FACTOR.get(condition, 1.0)
    road_mult = ROAD_TYPE_MULTIPLIER.get(road_type, 1.0)
    raw = BASE_TIME * distance / 10 / speed * cond * road_mult
    return max(1, math.ceil(raw))


def travel(
    db: Session, player_id: int, to_location_id: int, vehicle: str, condition: str
) -> dict:
    profile = (
        db.query(PlayerProfile).filter(PlayerProfile.id == player_id).first()
    )
    if not profile:
        raise ValueError(f"Player {player_id} not found")

    target = db.query(Location).filter(Location.id == to_location_id).first()
    if not target:
        raise ValueError(f"Location {to_location_id} not found")

    from_id = profile.current_location_id
    if from_id is None:
        raise ValueError("Player has no current location")

    if from_id == to_location_id:
        raise ValueError("Already at destination")

    road = find_road(db, from_id, to_location_id)
    if not road:
        raise ValueError("No route")

    duration = calc_duration(road.distance, road.road_type, vehicle, condition)

    profile.current_location_id = to_location_id
    profile.world_time += duration
    if profile.world_time >= 1440:
        days = profile.world_time // 1440
        profile.world_day += days
        profile.world_time = profile.world_time % 1440

    db.commit()
    db.refresh(profile)

    return {
        "from": from_id,
        "to": to_location_id,
        "duration": duration,
        "vehicle": vehicle,
        "arrival_time": profile.world_time,
        "world_day": profile.world_day,
    }