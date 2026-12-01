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


class TravelRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    to_location_id: int
    vehicle: str = "walking"
    condition: str = "normal"


class TravelResponse(BaseModel):
    from_: int
    to: int
    duration: int
    vehicle: str
    arrival_time: int
    world_day: int

    model_config = ConfigDict(populate_by_name=True)


class LocationInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    location_type: str
    x: int
    y: int
    region_id: int
    owner_faction_id: int | None


class RoadInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    from_location_id: int
    to_location_id: int
    distance: int
    road_type: str


class MapData(BaseModel):
    regions: list[dict]
    locations: list[LocationInfo]
    roads: list[RoadInfo]


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    prompt: str
    max_tokens: int = 256


class GenerateResponse(BaseModel):
    text: str
    tokens: int
    duration_ms: int
    tokens_per_sec: float
    runtime: str


class JsonGenerateResponse(BaseModel):
    json: dict | None
    text: str
    duration_ms: int
    runtime: str


class NpcProfileCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    personality: dict[str, int] | None = None
    summary: str | None = None


class NpcProfileResponse(BaseModel):
    id: int
    npc_id: int
    personality: dict
    summary: str | None
    current_goal_id: int | None


class NpcGoalCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    goal_text: str
    goal_type: str
    priority: int = 1
    world_day: int | None = None


class NpcGoalResponse(BaseModel):
    id: int
    npc_id: int
    goal_text: str
    goal_type: str
    priority: int
    status: str
    world_day_created: int | None


class NpcScheduleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    location_id: int
    start_hour: int
    end_hour: int
    activity: str
    day_of_week: int | None = None


class NpcScheduleResponse(BaseModel):
    id: int
    npc_id: int
    location_id: int
    start_hour: int
    end_hour: int
    activity: str
    day_of_week: int | None


class NpcMemoryResponse(BaseModel):
    id: int
    npc_id: int
    memory_text: str
    importance: int
    memory_type: str
    world_day: int | None
    world_time: int | None
    source_event_id: int | None
    location_id: int | None
    participant_ids: list[int]


class NpcDialogueRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    message: str
    max_tokens: int = 256


class NpcDialogueResponse(BaseModel):
    reply: str
    attitude: int
    used_memories: list[int]
    runtime: str | None


class AttitudeAdjustRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    delta: int