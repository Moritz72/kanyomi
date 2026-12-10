from collections import defaultdict
from dataclasses import dataclass
from typing import NamedTuple, Self

from kanyomi.common import katakana_to_hiragana
from kanyomi.kanji import KanjiReader
from kanyomi.kanji.kanji_reader import KanjiReadingPair
from kanyomi.sources.common import WordReadingPair


class WordReadingsPair(NamedTuple):
    """A (word, readings) pair."""

    word: str
    readings: list[str]
    sources: set[str]

    @classmethod
    def from_word_readings(cls, word_readings: list[WordReadingPair]) -> Self:
        """Combine the given (word, reading) pairs."""
        word = word_readings[0].word
        readings = defaultdict(str)

        for word_reading in word_readings:
            key = katakana_to_hiragana(word_reading.reading)
            readings[key] = word_reading.reading

        return cls(
            word,
            list(readings.values()),
            {word_reading.source for word_reading in word_readings},
        )


@dataclass
class DictionaryEntry:
    """A word with with readings and per kanji reading matches."""

    word: str
    readings: list[str]
    readings_unmatched: list[str]
    reading_matches: list[list[KanjiReadingPair]]
    sources: set[str]
    disambiguation: str | None = None

    @classmethod
    def from_word_readings(
        cls, word_readings: WordReadingsPair, *, reader: KanjiReader
    ) -> Self:
        """Enrich the given word readings with reading matches."""
        potential_matches = [
            reader.match_reading(word_readings.word, reading)
            for reading in word_readings.readings
        ]

        readings = []
        readings_unmatched = []
        reading_matches = []

        for reading, potential_match in zip(word_readings.readings, potential_matches):
            if potential_match is not None:
                readings.append(reading)
                reading_matches.append(potential_match)
            else:
                readings_unmatched.append(reading)

        return cls(
            word=word_readings.word,
            readings=readings,
            readings_unmatched=readings_unmatched,
            reading_matches=reading_matches,
            sources=set(word_readings.sources),
        )
