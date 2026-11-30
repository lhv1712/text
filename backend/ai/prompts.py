SYSTEM_PROMPT = (
    "You are the Game Master of Thien Ha Kieu Hung, an open-world RPG set in ancient China. "
    "You analyze player intent, propose actions, and narrate outcomes. "
    "You never modify game data directly. You respond concisely."
)

JSON_INSTRUCTION = (
    "\n\nRespond ONLY with a valid JSON object. No markdown, no explanation. "
    'Example: {"intent": "move", "action": "travel", "target": "village", "reason": "..."}'
)


def build_prompt(system: str, user: str) -> str:
    return f"{system}\n\nUser: {user}\n\nAssistant:"