import regex

from kanyomi.common import HIRAGANA_REGEX, KANJI_REGEX, KATAKANA_REGEX
from kanyomi.sources.common import WordReadingPair

_SPECIAL_REGEX = r"々〆ヶー・"


def _is_valid(word_reading: WordReadingPair) -> bool:
    """Check if the given pair is valid."""
    word, reading, _, _ = word_reading

    pattern = rf"[{KANJI_REGEX}{HIRAGANA_REGEX}{KATAKANA_REGEX}{_SPECIAL_REGEX}]" "+"
    if not regex.fullmatch(pattern, word):
        return False

    if not regex.search(KANJI_REGEX, word):
        return False

    if len(reading) == 0:
        return False

    if not regex.fullmatch(rf"[{HIRAGANA_REGEX}{KATAKANA_REGEX}]+", reading[0]):
        return False

    return len(reading) > 1 or len(word) > 1


def validate_word_readings(
    word_readings: list[WordReadingPair], *, max_length: int
) -> list[WordReadingPair]:
    """Return all valid word readings as a dictionary keyed by word."""
    valid_word_readings = []

    for word_reading in word_readings:
        if word_reading.proper_noun:
            continue

        if not _is_valid(word_reading):
            continue

        if len(word_reading.word) > max_length:
            continue

        valid_word_readings.append(word_reading)

    return valid_word_readings
