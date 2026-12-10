from enum import Enum, StrEnum
from typing import NamedTuple


class KanjiReadingType(StrEnum):
    """Type of a reading (on or kun)."""

    ON = "on"
    KUN = "kun"


class KanjiReadingLevel(int, Enum):
    """Difficulty level of a reading."""

    ELEMENTARY = 0
    MIDDLE = 1
    HIGH = 2
    OUTSIDE = 3


class KanjiReading(NamedTuple):
    """Reading of a kanji."""

    kanji: str
    reading: str
    type: KanjiReadingType
    level: KanjiReadingLevel
