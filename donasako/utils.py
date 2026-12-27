import re
import unicodedata


def slugify(text: str) -> str:
    plain = unicodedata.normalize('NFD', text.lower())
    plain = re.sub(r"[\u0300-\u036f'\u2019]", '', plain)
    return re.sub(r'[^a-z0-9]+', '-', plain).strip('-')


def reading_minutes(text: str, words_per_minute: int = 183) -> int:
    return max(1, round(len(text.split()) / words_per_minute))
