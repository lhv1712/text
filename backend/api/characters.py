from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.api.schemas import CharacterCreateRequest, CharacterResponse, SaveRequest
from backend.database.connection import get_db
from backend.engine.character import (
    create_character,
    list_characters,
    load_character,
    load_game,
    save_character,
)

router = APIRouter(prefix="/characters", tags=["characters"])


@router.post("", response_model=CharacterResponse, status_code=201)
def create(req: CharacterCreateRequest, db: Session = Depends(get_db)):
    try:
        char = create_character(db, req.name, req.background, req.location_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return load_character(db, char.id)


@router.get("", response_model=list[CharacterResponse])
def list_all(db: Session = Depends(get_db)):
    return list_characters(db)


@router.get("/{character_id}", response_model=CharacterResponse)
def get(character_id: int, db: Session = Depends(get_db)):
    try:
        return load_character(db, character_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/{character_id}/save", status_code=201)
def save(character_id: int, req: SaveRequest, db: Session = Depends(get_db)):
    try:
        game_save = save_character(db, character_id, req.name)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return {"id": game_save.id, "name": game_save.name}


@router.post("/{character_id}/load", response_model=CharacterResponse)
def load(character_id: int, db: Session = Depends(get_db)):
    try:
        return load_game(db, character_id)
    except ValueError as e:
        msg = str(e)
        status = 400 if "newer" in msg else 404
        raise HTTPException(status_code=status, detail=msg)