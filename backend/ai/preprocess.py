import re

MAX_PROMPT_CHARS = 4000

# Latin lowercase/accented (incl. Vietnamese) followed by uppercase
_LOWER = "a-zàáảãạăắằẳẵặâấầẩẫậđèéẻẽẹêếềểễệìíỉĩịòóỏõọôốồổỗộơớờởỡợùúủũụưứừửữựỳýỷỹỵ"
_UPPER = "A-ZÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ"


def preprocess_prompt(text: str) -> str:
    """Normalise and bound the prompt before sending to the model."""
    text = (text or "").replace("\r", " ").replace("\n", " ")
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_PROMPT_CHARS]


def postprocess_text(text: str) -> str:
    """Clean model output: drop echoed role, fix spacing and punctuation."""
    text = (text or "").strip()
    if text.lower().startswith("assistant:"):
        text = text.split(":", 1)[1].strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s+([,.!?;:])", r"\1", text)
    text = re.sub(r"([,.!?;:])(?=[^\s])", r"\1 ", text)
    # Insert a space between a lowercase/accented letter and an uppercase letter
    # (helps proper nouns like "ThiênHà" -> "Thiên Hà").
    text = re.sub(rf"(?<=[{_LOWER}])(?=[{_UPPER}])", " ", text)
    return text.strip()