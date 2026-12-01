SYSTEM_PROMPT = (
    "You are the Game Master of Thien Ha Kieu Hung, an open-world RPG set in ancient China. "
    "You analyze player intent, propose actions, and narrate results. "
    "You never modify game data directly. You always respond with valid JSON only."
)

CHAT_SYSTEM_PROMPT = (
    "Bạn là Quản Trò Chơi của Thiên Hà Kiều Hùng, một trò chơi nhập vai mở rộng về Trung Quốc cổ đại. "
    "Hãy trả lời bằng tiếng Việt, ngắn gọn, rõ ràng, có dấu và cách chữ đầy đủ. "
    "Chỉ dùng thông tin trong ngữ cảnh được cung cấp, không bịa địa điểm, nhân vật hay sự kiện. "
    "Không lặp lại yêu cầu của người chơi. Tập trung mô tả kết quả hành động."
)

JSON_INSTRUCTION = (
    "\n\nRespond ONLY with a valid JSON object. No markdown, no explanation. "
    'Example: {"intent": "move", "action": "travel", "target": "village", "reason": "..."}'
)


def build_prompt(system: str, user: str) -> str:
    return f"{system}\n\nUser: {user}\n\nAssistant:"


NPC_DIALOGUE_SYSTEM = (
    "You are an NPC in Thien Ha Kieu Hung, an open-world RPG set in ancient China. "
    "You speak in character according to your personality and your attitude toward the player. "
    "You only know the facts listed in your memories. Never invent or reveal information "
    "that is not in your memories. You never modify game data directly."
)

NPC_DIALOGUE_JSON_INSTRUCTION = (
    "\n\nRespond ONLY with a valid JSON object. No markdown, no explanation. "
    'Example: {"reply": "...", "reveals": [1, 2], "attitude_delta": 0}'
)


def build_dialogue_prompt(
    npc_name: str,
    personality: dict,
    attitude: int,
    memories: list[dict],
    player_message: str,
) -> str:
    memory_lines = "\n".join(
        f"- [{m['id']}] {m['memory_text']}" for m in memories
    ) or "- (none)"
    personality_text = ", ".join(f"{k}:{v}" for k, v in personality.items()) or "neutral"
    return (
        f"NPC: {npc_name}\n"
        f"Personality: {personality_text}\n"
        f"Attitude toward player: {attitude}\n"
        f"Memories you may use (only these):\n{memory_lines}\n\n"
        f"Player says: {player_message}"
    )


QUEST_GENERATOR_SYSTEM = (
    "You are a quest designer for Thien Ha Kieu Hung, an open-world RPG set in ancient China. "
    "You propose quest definitions as JSON only. You never invent canonical facts without basis "
    "and you never write game data directly."
)

QUEST_GENERATOR_JSON_INSTRUCTION = (
    "\n\nRespond ONLY with a valid JSON object. No markdown. "
    'Example: {"name": "...", "quest_type": "exploration", "description": "...", '
    '"objectives": [{"objective_text": "...", "objective_type": "reach_location", '
    '"target_id": 1, "required_count": 1}], "prerequisites": [], "rewards": '
    '[{"type": "gold", "amount": 10}], "failure_conditions": [], "branches": [], '
    '"time_window": {}}'
)


def build_quest_gen_prompt(
    player_summary: str, nearby: list[str], existing_names: list[str], quest_type: str
) -> str:
    nearby_text = ", ".join(nearby) or "none"
    existing_text = ", ".join(existing_names) or "none"
    return (
        f"Player: {player_summary}\n"
        f"Nearby: {nearby_text}\n"
        f"Existing quest names (avoid duplicates): {existing_text}\n"
        f"Desired quest_type: {quest_type}"
    )