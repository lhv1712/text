from sqlalchemy import (
    JSON,
    Column,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base, TimestampMixin


class WorldRegion(Base, TimestampMixin):
    __tablename__ = "world_regions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("world_regions.id"), nullable=True
    )

    parent: Mapped["WorldRegion | None"] = relationship(
        "WorldRegion", remote_side="WorldRegion.id", back_populates="children"
    )
    children: Mapped[list["WorldRegion"]] = relationship(
        "WorldRegion", back_populates="parent"
    )


class Faction(Base, TimestampMixin):
    __tablename__ = "factions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    leader_id: Mapped[int | None] = mapped_column(
        ForeignKey("characters.id"), nullable=True
    )
    reputation: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("factions.id"), nullable=True
    )

    leader: Mapped["Character | None"] = relationship(
        "Character", foreign_keys="Faction.leader_id"
    )
    parent: Mapped["Faction | None"] = relationship(
        "Faction", remote_side="Faction.id", back_populates="children"
    )
    children: Mapped[list["Faction"]] = relationship(
        "Faction", back_populates="parent"
    )


class Location(Base, TimestampMixin):
    __tablename__ = "locations"
    __table_args__ = (
        Index("ix_locations_region_id", "region_id"),
        Index("ix_locations_owner_faction_id", "owner_faction_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    region_id: Mapped[int] = mapped_column(
        ForeignKey("world_regions.id"), nullable=False
    )
    location_type: Mapped[str] = mapped_column(String(50), nullable=False)
    x: Mapped[int] = mapped_column(Integer, nullable=False)
    y: Mapped[int] = mapped_column(Integer, nullable=False)
    defense: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_faction_id: Mapped[int | None] = mapped_column(
        ForeignKey("factions.id"), nullable=True
    )

    region: Mapped["WorldRegion"] = relationship("WorldRegion")
    owner_faction: Mapped["Faction | None"] = relationship("Faction")


class Character(Base, TimestampMixin):
    __tablename__ = "characters"
    __table_args__ = (
        Index("ix_characters_location_id", "location_id"),
        Index("ix_characters_faction_id", "faction_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    character_type: Mapped[str] = mapped_column(String(50), nullable=False)
    location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id"), nullable=True
    )
    faction_id: Mapped[int | None] = mapped_column(
        ForeignKey("factions.id"), nullable=True
    )
    is_alive: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    background: Mapped[str | None] = mapped_column(String(50), nullable=True)
    hp: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    max_hp: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    stamina: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    max_stamina: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    morale: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    max_morale: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    experience: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reputation: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    world_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    world_time: Mapped[int | None] = mapped_column(Integer, nullable=True)

    location: Mapped["Location | None"] = relationship("Location")
    faction: Mapped["Faction | None"] = relationship(
        "Faction", foreign_keys="Character.faction_id"
    )
    attributes: Mapped[list["CharacterAttribute"]] = relationship(
        "CharacterAttribute", back_populates="character"
    )


class CharacterAttribute(Base, TimestampMixin):
    __tablename__ = "character_attributes"
    __table_args__ = (
        UniqueConstraint("character_id", "attribute_name"),
        Index("ix_character_attributes_character_id", "character_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        ForeignKey("characters.id"), nullable=False
    )
    attribute_name: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[int] = mapped_column(Integer, nullable=False)

    character: Mapped["Character"] = relationship(
        "Character", back_populates="attributes"
    )


class Relationship(Base, TimestampMixin):
    __tablename__ = "relationships"
    __table_args__ = (
        UniqueConstraint("character_a_id", "character_b_id", "relationship_type"),
        Index("ix_relationships_character_a_id", "character_a_id"),
        Index("ix_relationships_character_b_id", "character_b_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_a_id: Mapped[int] = mapped_column(
        ForeignKey("characters.id"), nullable=False
    )
    character_b_id: Mapped[int] = mapped_column(
        ForeignKey("characters.id"), nullable=False
    )
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    character_a: Mapped["Character"] = relationship(
        "Character", foreign_keys="Relationship.character_a_id"
    )
    character_b: Mapped["Character"] = relationship(
        "Character", foreign_keys="Relationship.character_b_id"
    )


class PlayerProfile(Base, TimestampMixin):
    __tablename__ = "player_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        ForeignKey("characters.id"), nullable=False, unique=True
    )
    world_day: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    world_time: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    current_location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id"), nullable=True
    )
    gold: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    character: Mapped["Character"] = relationship("Character")
    current_location: Mapped["Location | None"] = relationship("Location")


class PlayerInventory(Base, TimestampMixin):
    __tablename__ = "player_inventory"
    __table_args__ = (Index("ix_player_inventory_item_id", "item_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    item_id: Mapped[int | None] = mapped_column(
        ForeignKey("items.id"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    item_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_equipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    item: Mapped["Item | None"] = relationship("Item")


class PlayerSkill(Base, TimestampMixin):
    __tablename__ = "player_skills"
    __table_args__ = (UniqueConstraint("player_id", "skill_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    skill_name: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")


class Quest(Base, TimestampMixin):
    __tablename__ = "quests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    quest_type: Mapped[str] = mapped_column(String(50), nullable=False)
    is_active: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    objectives: Mapped[str | None] = mapped_column(Text, nullable=True)
    prerequisites: Mapped[str | None] = mapped_column(Text, nullable=True)
    rewards: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    branches: Mapped[str | None] = mapped_column(Text, nullable=True)
    time_window: Mapped[str | None] = mapped_column(Text, nullable=True)


class QuestInstance(Base, TimestampMixin):
    __tablename__ = "quest_instances"
    __table_args__ = (
        Index("ix_quest_instances_quest_id", "quest_id"),
        Index("ix_quest_instances_player_id", "player_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quest_id: Mapped[int] = mapped_column(ForeignKey("quests.id"), nullable=False)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    world_day_started: Mapped[int | None] = mapped_column(Integer, nullable=True)
    world_day_completed: Mapped[int | None] = mapped_column(Integer, nullable=True)

    quest: Mapped["Quest"] = relationship("Quest")
    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    objectives: Mapped[list["QuestObjective"]] = relationship(
        "QuestObjective", back_populates="quest_instance"
    )


class QuestObjective(Base, TimestampMixin):
    __tablename__ = "quest_objectives"
    __table_args__ = (
        Index("ix_quest_objectives_quest_instance_id", "quest_instance_id"),
        Index("ix_quest_objectives_instance_group", "quest_instance_id", "objective_group"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quest_instance_id: Mapped[int] = mapped_column(
        ForeignKey("quest_instances.id"), nullable=False
    )
    objective_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_type: Mapped[str] = mapped_column(
        String(30), default="flag", nullable=False
    )
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    current_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_group: Mapped[str | None] = mapped_column(String(50), nullable=True)

    quest_instance: Mapped["QuestInstance"] = relationship(
        "QuestInstance", back_populates="objectives"
    )


class WorldEvent(Base, TimestampMixin):
    __tablename__ = "world_events"
    __table_args__ = (
        Index("ix_world_events_world_day_world_time", "world_day", "world_time"),
        Index("ix_world_events_is_processed", "is_processed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    world_day: Mapped[int] = mapped_column(Integer, nullable=False)
    world_time: Mapped[int] = mapped_column(Integer, nullable=False)
    location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id"), nullable=True
    )
    is_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    location: Mapped["Location | None"] = relationship("Location")


class TimelineEvent(Base, TimestampMixin):
    __tablename__ = "timeline_events"
    __table_args__ = (Index("ix_timeline_events_world_day_world_time", "world_day", "world_time"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    world_day: Mapped[int] = mapped_column(Integer, nullable=False)
    world_time: Mapped[int] = mapped_column(Integer, nullable=False)
    source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_verified: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class NpcMemory(Base, TimestampMixin):
    __tablename__ = "npc_memory"
    __table_args__ = (
        Index("ix_npc_memory_npc_id", "npc_id"),
        Index("ix_npc_memory_npc_id_type", "npc_id", "memory_type"),
        Index("ix_npc_memory_npc_id_importance", "npc_id", "importance"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[int] = mapped_column(ForeignKey("characters.id"), nullable=False)
    memory_text: Mapped[str] = mapped_column(Text, nullable=False)
    importance: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    world_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    world_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_event_id: Mapped[int | None] = mapped_column(
        ForeignKey("world_events.id"), nullable=True
    )
    memory_type: Mapped[str] = mapped_column(
        String(10), default="short", nullable=False
    )
    location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id"), nullable=True
    )
    participant_ids: Mapped[str | None] = mapped_column(Text, nullable=True)
    decay_at_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    promoted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    npc: Mapped["Character"] = relationship("Character")
    source_event: Mapped["WorldEvent | None"] = relationship("WorldEvent")
    location: Mapped["Location | None"] = relationship("Location")


class NpcProfile(Base, TimestampMixin):
    __tablename__ = "npc_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[int] = mapped_column(
        ForeignKey("characters.id"), nullable=False, unique=True
    )
    personality: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_goal_id: Mapped[int | None] = mapped_column(
        ForeignKey("npc_goals.id"), nullable=True
    )

    npc: Mapped["Character"] = relationship("Character")
    current_goal: Mapped["NpcGoal | None"] = relationship(
        "NpcGoal", foreign_keys="NpcProfile.current_goal_id"
    )


class NpcGoal(Base, TimestampMixin):
    __tablename__ = "npc_goals"
    __table_args__ = (Index("ix_npc_goals_npc_id", "npc_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[int] = mapped_column(ForeignKey("characters.id"), nullable=False)
    goal_text: Mapped[str] = mapped_column(Text, nullable=False)
    goal_type: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    world_day_created: Mapped[int | None] = mapped_column(Integer, nullable=True)

    npc: Mapped["Character"] = relationship("Character")


class NpcSchedule(Base, TimestampMixin):
    __tablename__ = "npc_schedules"
    __table_args__ = (Index("ix_npc_schedules_npc_id", "npc_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    npc_id: Mapped[int] = mapped_column(ForeignKey("characters.id"), nullable=False)
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    start_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    end_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    activity: Mapped[str] = mapped_column(String(255), nullable=False)
    day_of_week: Mapped[int | None] = mapped_column(Integer, nullable=True)

    npc: Mapped["Character"] = relationship("Character")
    location: Mapped["Location"] = relationship("Location")


class StoryLog(Base, TimestampMixin):
    __tablename__ = "story_logs"
    __table_args__ = (Index("ix_story_logs_player_id", "player_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    log_text: Mapped[str] = mapped_column(Text, nullable=False)
    world_day: Mapped[int] = mapped_column(Integer, nullable=False)
    world_time: Mapped[int] = mapped_column(Integer, nullable=False)
    log_type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")


class WorldState(Base, TimestampMixin):
    __tablename__ = "world_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class GameSave(Base, TimestampMixin):
    __tablename__ = "game_saves"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    save_data: Mapped[str] = mapped_column(Text, nullable=False)
    world_day: Mapped[int | None] = mapped_column(Integer, nullable=True)
    world_time: Mapped[int | None] = mapped_column(Integer, nullable=True)
    save_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class Road(Base, TimestampMixin):
    __tablename__ = "roads"
    __table_args__ = (
        UniqueConstraint("from_location_id", "to_location_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    from_location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    to_location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    distance: Mapped[int] = mapped_column(Integer, nullable=False)
    road_type: Mapped[str] = mapped_column(String(20), nullable=False)

    from_location: Mapped["Location"] = relationship(
        "Location", foreign_keys="Road.from_location_id"
    )
    to_location: Mapped["Location"] = relationship(
        "Location", foreign_keys="Road.to_location_id"
    )


class DiscoveredLocation(Base, TimestampMixin):
    __tablename__ = "discovered_locations"
    __table_args__ = (
        UniqueConstraint("player_id", "location_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    discovered_day: Mapped[int] = mapped_column(Integer, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    location: Mapped["Location"] = relationship("Location")


class FactionRelation(Base, TimestampMixin):
    __tablename__ = "faction_relations"
    __table_args__ = (
        UniqueConstraint("faction_a_id", "faction_b_id"),
        Index("ix_faction_relations_a", "faction_a_id"),
        Index("ix_faction_relations_b", "faction_b_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_a_id: Mapped[int] = mapped_column(
        ForeignKey("factions.id"), nullable=False
    )
    faction_b_id: Mapped[int] = mapped_column(
        ForeignKey("factions.id"), nullable=False
    )
    relation_type: Mapped[str] = mapped_column(String(20), nullable=False)
    value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    world_day: Mapped[int | None] = mapped_column(Integer, nullable=True)

    faction_a: Mapped["Faction"] = relationship(
        "Faction", foreign_keys="FactionRelation.faction_a_id"
    )
    faction_b: Mapped["Faction"] = relationship(
        "Faction", foreign_keys="FactionRelation.faction_b_id"
    )


class PlayerFactionReputation(Base, TimestampMixin):
    __tablename__ = "player_faction_reputation"
    __table_args__ = (
        UniqueConstraint("player_id", "faction_id"),
        Index("ix_player_faction_reputation_faction_id", "faction_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    faction_id: Mapped[int] = mapped_column(
        ForeignKey("factions.id"), nullable=False
    )
    value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    faction: Mapped["Faction"] = relationship("Faction")


class Item(Base, TimestampMixin):
    __tablename__ = "items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    item_type: Mapped[str] = mapped_column(String(50), nullable=False)
    base_price: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    weight: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_equipment: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    effects: Mapped[str | None] = mapped_column(Text, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Property(Base, TimestampMixin):
    __tablename__ = "properties"
    __table_args__ = (Index("ix_properties_player_id", "player_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    property_type: Mapped[str] = mapped_column(String(50), nullable=False)
    purchase_price: Mapped[int] = mapped_column(Integer, nullable=False)
    created_day: Mapped[int] = mapped_column(Integer, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    location: Mapped["Location"] = relationship("Location")


class Business(Base, TimestampMixin):
    __tablename__ = "businesses"
    __table_args__ = (Index("ix_businesses_player_id", "player_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False
    )
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    business_type: Mapped[str] = mapped_column(String(50), nullable=False)
    level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    income_per_day: Mapped[int] = mapped_column(Integer, nullable=False)
    tax_rate: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    created_day: Mapped[int] = mapped_column(Integer, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")
    location: Mapped["Location"] = relationship("Location")


class PlayerTreasury(Base, TimestampMixin):
    __tablename__ = "player_treasury"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    player_id: Mapped[int] = mapped_column(
        ForeignKey("player_profiles.id"), nullable=False, unique=True
    )
    balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accrued_day: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    player: Mapped["PlayerProfile"] = relationship("PlayerProfile")


class TroopType(Base, TimestampMixin):
    __tablename__ = "troop_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    attack: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    defense: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    speed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    counter_vs: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)


class Army(Base, TimestampMixin):
    __tablename__ = "armies"
    __table_args__ = (
        Index("ix_armies_faction_id", "faction_id"),
        Index("ix_armies_location_id", "location_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(
        ForeignKey("factions.id"), nullable=False
    )
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False
    )
    commander_id: Mapped[int | None] = mapped_column(
        ForeignKey("characters.id"), nullable=True
    )
    size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    morale: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    composition: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_day: Mapped[int] = mapped_column(Integer, nullable=False)

    faction: Mapped["Faction"] = relationship("Faction")
    location: Mapped["Location"] = relationship("Location")
    commander: Mapped["Character | None"] = relationship("Character")


class Campaign(Base, TimestampMixin):
    __tablename__ = "campaigns"
    __table_args__ = (Index("ix_campaigns_faction_id", "faction_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    faction_id: Mapped[int] = mapped_column(
        ForeignKey("factions.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    start_day: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)

    faction: Mapped["Faction"] = relationship("Faction")


class Battle(Base, TimestampMixin):
    __tablename__ = "battles"
    __table_args__ = (Index("ix_battles_campaign_id", "campaign_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[int | None] = mapped_column(
        ForeignKey("campaigns.id"), nullable=True
    )
    attacker_army_id: Mapped[int | None] = mapped_column(
        ForeignKey("armies.id"), nullable=True
    )
    defender_army_id: Mapped[int | None] = mapped_column(
        ForeignKey("armies.id"), nullable=True
    )
    location_id: Mapped[int | None] = mapped_column(
        ForeignKey("locations.id"), nullable=True
    )
    winner: Mapped[str] = mapped_column(String(20), nullable=False)
    attacker_losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    defender_losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    world_day: Mapped[int] = mapped_column(Integer, nullable=False)

    campaign: Mapped["Campaign | None"] = relationship("Campaign")
    attacker_army: Mapped["Army | None"] = relationship(
        "Army", foreign_keys="Battle.attacker_army_id"
    )
    defender_army: Mapped["Army | None"] = relationship(
        "Army", foreign_keys="Battle.defender_army_id"
    )
    location: Mapped["Location | None"] = relationship("Location")


class Population(Base, TimestampMixin):
    __tablename__ = "populations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(
        ForeignKey("locations.id"), nullable=False, unique=True
    )
    size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    growth_rate: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_updated_day: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    location: Mapped["Location"] = relationship("Location")