import json
from collections.abc import Iterable
from typing import NamedTuple

from kanyomi.common import get_data, is_kana, katakana_to_hiragana
from kanyomi.kanji.common import KanjiReading, KanjiReadingLevel
from kanyomi.kanji.kanjidic import KanjidicReading, get_kanjidic_table
from kanyomi.kanji.mext import MextItem, get_mext_table
from kanyomi.kanji.transformations import (
    KanjiReadingVariation,
    ReadingTransformation,
    get_variations,
    resolve_noma,
)


class KanjiReadingPair(NamedTuple):
    """A (kanji, reading) pair."""

    kanji: str
    reading: KanjiReadingVariation


def _combine_kanji_entries(
    kanji: str, kanjidic: list[KanjidicReading], mext: MextItem
) -> list[KanjiReading]:
    """Combine the kanji reading entries from kanjidic and MEXT."""
    return [
        KanjiReading(kanji, text, type_, mext.get(text, KanjiReadingLevel.OUTSIDE))
        for text, type_ in kanjidic
    ]


def _get_reading_table() -> dict[str, list[KanjiReading]]:
    """Return the combined table from kanjidic and MEXT."""
    kanjidic_table = get_kanjidic_table()
    mext_table = get_mext_table()
    return {
        kanji: _combine_kanji_entries(kanji, entry, mext_table.get(kanji, {}))
        for kanji, entry in kanjidic_table.items()
    }


class KanjiReader:
    """Reader for Japanese words."""

    def __init__(self) -> None:
        """Initialize the instance."""
        self._table = _get_reading_table()

        special_matches_data = get_data("special_matches.json").read_text()
        self._special_matches: dict[str, list[str]] = json.loads(special_matches_data)

        irregular_readings_data = get_data("irregular_readings.json").read_text()
        self._irregular_readings: dict[str, list[str]] = {
            resolve_noma(k): [katakana_to_hiragana(item["reading"]) for item in v]
            for k, v in json.loads(irregular_readings_data).items()
        }
        self._irregular_readings_length_max = max(
            len(value) for value in self._irregular_readings.values()
        )

    def _match_kana(self, word: str, reading: str) -> list[KanjiReadingPair] | None:
        """Match the given word and reading for kana."""
        if not reading.startswith(word[0]):
            return None
        return self._match(word[1:], reading[1:])

    def _match_variations(
        self,
        word: str,
        reading: str,
        variations: Iterable[KanjiReadingVariation],
        *,
        offset: int = 1,
    ) -> list[KanjiReadingPair] | None:
        """Match the given word and reading for all variations."""
        for variation in variations:
            if not reading.startswith(variation.reading):
                continue
            if not word.startswith(variation.suffix, offset):
                continue

            rest = self._match(word[offset:], reading[len(variation.reading) :])
            if rest is not None:
                return [KanjiReadingPair(word[:offset], variation), *rest]

        return None

    def _match_kanji(self, word: str, reading: str) -> list[KanjiReadingPair] | None:
        """Match the given word and reading for kanji."""
        for i in range(self._irregular_readings_length_max):
            irregular_matches = self._irregular_readings.get(word[: i + 1])
            if irregular_matches is None:
                continue

            variations = [
                variation
                for irregular_match in irregular_matches
                for variation in get_variations(irregular_match)
            ]
            for variation in variations:
                variation.transformations.add(ReadingTransformation.IRREGULAR)

            match = self._match_variations(word, reading, variations, offset=i + 1)
            if match is not None:
                return match

        for i in range(3):
            special_matches = self._special_matches.get(word[: i + 1])
            if special_matches is None:
                continue

            variations = [
                variation
                for special_match in special_matches
                for variation in get_variations(special_match)
            ]
            for variation in variations:
                variation.transformations.add(ReadingTransformation.SPECIAL)

            match = self._match_variations(word, reading, variations, offset=i + 1)
            if match is not None:
                return match

        variations = (
            variation
            for item in self.get_readings(word[0])
            for variation in get_variations(katakana_to_hiragana(item.reading))
        )
        return self._match_variations(word, reading, variations)

    def _match(self, word: str, reading: str) -> list[KanjiReadingPair] | None:
        """Match the given word and reading."""
        if not word:
            return [] if not reading else None

        if is_kana(word[0]):
            return self._match_kana(word, reading)
        return self._match_kanji(word, reading)

    def get_dict(self) -> dict[str, list[KanjiReading]]:
        """Return the full readings dictionary."""
        return self._table

    def get_readings(self, kanji: str) -> list[KanjiReading]:
        """Return all readings for the given kanji."""
        return self._table.get(kanji, [])

    def match_reading(self, word: str, reading: str) -> list[KanjiReadingPair] | None:
        """Match the kanji of the given word to the given reading."""
        word = katakana_to_hiragana(word)
        word = resolve_noma(word)
        reading = katakana_to_hiragana(reading)
        return self._match(word, reading)
