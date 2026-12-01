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
    player_id: int | None = None
    current_location_id: int | None = None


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


class QuestObjectiveInput(BaseModel):
    model_config = ConfigDict(extra="ignore")
    objective_text: str
    objective_type: str = "flag"
    target_id: int | None = None
    required_count: int = 1
    objective_group: str | None = None
    objective_order: int | None = None


class QuestCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    description: str | None = None
    quest_type: str
    objectives: list[QuestObjectiveInput]
    prerequisites: list[dict] = []
    rewards: list[dict] = []
    failure_conditions: list[str] = []
    branches: list[dict] = []
    time_window: dict = {}


class QuestResponse(BaseModel):
    id: int
    name: str
    description: str | None
    quest_type: str
    is_active: int
    objectives: list[dict]
    prerequisites: list[dict]
    rewards: list[dict]
    failure_conditions: list[str]
    branches: list[dict]
    time_window: dict


class QuestAcceptRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int


class QuestProgressRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    delta: int = 1


class QuestFailRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    reason: str = "failed"


class QuestGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    quest_type: str = "dynamic"


class QuestObjectiveResponse(BaseModel):
    id: int
    quest_instance_id: int
    objective_text: str
    is_completed: int
    objective_order: int
    objective_type: str
    target_id: int | None
    required_count: int
    current_count: int
    objective_group: str | None


class QuestInstanceResponse(BaseModel):
    id: int
    quest_id: int
    player_id: int
    status: str
    world_day_started: int | None
    world_day_completed: int | None
    objectives: list[QuestObjectiveResponse]


class FactionCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    description: str | None = None
    leader_id: int | None = None
    parent_id: int | None = None


class FactionResponse(BaseModel):
    id: int
    name: str
    description: str | None
    leader_id: int | None
    reputation: int
    parent_id: int | None


class FactionLeaderRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    character_id: int


class FactionParentRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    parent_id: int | None


class FactionTerritoryRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    location_id: int


class FactionRelationRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    faction_a_id: int
    faction_b_id: int
    relation_type: str
    value: int = 0
    world_day: int = 1


class FactionTargetRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    target_id: int


class FactionReputationRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    delta: int


class FactionJoinRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    character_id: int


class ItemCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    item_type: str
    base_price: int
    weight: int = 0
    is_equipment: bool = False
    effects: dict | None = None
    description: str | None = None


class ItemResponse(BaseModel):
    id: int
    name: str
    item_type: str
    base_price: int
    weight: int
    is_equipment: int
    effects: dict
    description: str | None


class InventoryAddRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    item_id: int
    count: int = 1


class InventoryResponse(BaseModel):
    id: int
    player_id: int
    item_id: int | None
    item_name: str
    quantity: int
    item_type: str | None
    is_equipped: int


class TradeRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    item_id: int
    location_id: int
    count: int = 1
    day: int = 1


class PropertyBuyRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    location_id: int
    property_type: str
    day: int = 1


class PropertyResponse(BaseModel):
    id: int
    player_id: int
    location_id: int
    property_type: str
    purchase_price: int
    created_day: int


class BusinessBuyRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    location_id: int
    business_type: str
    day: int = 1


class BusinessResponse(BaseModel):
    id: int
    player_id: int
    location_id: int
    business_type: str
    level: int
    income_per_day: int
    tax_rate: int
    created_day: int


class TreasuryRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    player_id: int
    amount: int


class TroopTypeCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str
    attack: int
    defense: int
    speed: int
    cost: int
    counter_vs: str | None = None
    description: str | None = None


class TroopTypeResponse(BaseModel):
    id: int
    name: str
    attack: int
    defense: int
    speed: int
    cost: int
    counter_vs: str | None
    description: str | None


class ArmyCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    faction_id: int
    location_id: int
    commander_id: int | None = None
    composition: dict[str, int]
    day: int = 1


class ArmyResponse(BaseModel):
    id: int
    faction_id: int
    location_id: int
    commander_id: int | None
    size: int
    morale: int
    composition: dict[str, int]
    created_day: int


class ArmyTroopsRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    troop_type: str
    count: int


class CommanderRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    character_id: int


class CombatRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    attacker_id: int
    defender_id: int
    seed: int = 0


class BattleRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    attacker_army_id: int
    defender_army_id: int
    day: int = 1
    campaign_id: int | None = None


class SiegeRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    army_id: int
    location_id: int
    day: int = 1
    campaign_id: int | None = None


class CampaignCreateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    faction_id: int
    name: str
    day: int = 1


class BattleResponse(BaseModel):
    id: int
    campaign_id: int | None
    attacker_army_id: int | None
    defender_army_id: int | None
    location_id: int | None
    winner: str
    attacker_losses: int
    defender_losses: int
    world_day: int


class CampaignResponse(BaseModel):
    id: int
    faction_id: int
    name: str
    start_day: int
    status: str


class SimulateRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    day: int
    seed: int | None = None


class PopulationResponse(BaseModel):
    id: int
    location_id: int
    size: int
    growth_rate: int
    last_updated_day: int