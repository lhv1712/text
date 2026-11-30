from sqlalchemy.orm import Session

from backend.database.models import Road


def find_road(db: Session, loc_a: int, loc_b: int) -> Road | None:
    road = (
        db.query(Road)
        .filter(
            ((Road.from_location_id == loc_a) & (Road.to_location_id == loc_b))
            | ((Road.from_location_id == loc_b) & (Road.to_location_id == loc_a))
        )
        .first()
    )
    return road


def get_connected(db: Session, location_id: int) -> list[Road]:
    return (
        db.query(Road)
        .filter(
            (Road.from_location_id == location_id) | (Road.to_location_id == location_id)
        )
        .all()
    )