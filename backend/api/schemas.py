from pydantic import BaseModel, ConfigDict


class CharacterCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    background: str
    location_id: int | None = None


class SkillInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    skill_name: str
    level: int


class CharacterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    background: str | None
    level: int
    experience: int
    hp: int
    max_hp: int
    stamina: int
    max_stamina: int
    morale: int
    max_morale: int
    reputation: int
    attributes: dict[str, int]
    gold: int
    skills: list[SkillInfo]


class SaveRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = "autosave"