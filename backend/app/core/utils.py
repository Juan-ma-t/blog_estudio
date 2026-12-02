import math
import re
import unicodedata

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_WORD_RE = re.compile(r"\b\w+\b")


def slugify(value: str) -> str:
    """Convierte un texto (incluyendo acentos y eñes) en un slug URL seguro."""
    normalized = unicodedata.normalize("NFKD", value.strip())
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return _NON_ALNUM_RE.sub("-", ascii_text).strip("-")


def calculate_reading_time_min(
    content_md: str,
    words_per_minute: int = 200,
) -> int:
    """Calcula el tiempo estimado de lectura en minutos (mínimo 1 minuto)."""
    word_count = len(_WORD_RE.findall(content_md))
    return max(1, math.ceil(word_count / words_per_minute))
