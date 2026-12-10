from collections import defaultdict
from collections.abc import Callable, Generator
from dataclasses import dataclass
from functools import reduce

from kanyomi.aggregation.common import DictionaryEntry
from kanyomi.common import hiragana_to_katakana, katakana_to_hiragana


@dataclass(frozen=True)
class Predicate:
    """A predicate for evaluating strings."""

    representation: str
    evaluate: Callable[[str], bool]

    def __call__(self, text: str) -> bool:
        return self.evaluate(text)


def _has_length_factory(length: int) -> Predicate:
    """Return a predicate checking if a string has the given length."""
    return Predicate(length * "○", lambda text: len(text) == length)


def _starts_with_factory(character: str) -> Predicate:
    """Return a predicate checking if a string starts with a given character."""
    return Predicate(
        f"{character}〜", lambda text: len(text) > 1 and text.startswith(character)
    )


def _ends_with_factory(character: str) -> Predicate:
    """Return a predicate checking if a string ends with a given character."""
    return Predicate(
        f"〜{character}", lambda text: len(text) > 1 and text.endswith(character)
    )


def _strictly_contains_factory(character: str) -> Predicate:
    """Return a predicate checking if a string contains a given character."""
    return Predicate(f"〜{character}〜", lambda text: character in text[1:-1])


def _has_at_position_factory(index: int, length: int, character: str) -> Predicate:
    """Return a predicate checking if a string has the given character at a position."""
    return Predicate(
        "○" * index + character + "○" * (length - index - 1),
        lambda text: len(text) == length and text[index : index + 1] == character,
    )


def _has_from_start_factory(index: int, character: str) -> Predicate:
    """Return a predicate checking if a string has the given character from start."""
    return Predicate(
        f"{index * '○'}{character}〜", lambda text: text[index : index + 1] == character
    )


def _has_from_end_factory(index: int, character: str) -> Predicate:
    """Return a predicate checking if a string has the given character from end."""
    return Predicate(
        f"〜{character}{index * '○'}",
        lambda text: len(text) > index and text[-1 - index] == character,
    )


def _yield_predicates(readings: list[str]) -> Generator[Predicate]:
    """Yield predicates that hold for all given readings."""
    lengths = {len(reading) for reading in readings}
    if len(lengths) == 1:
        yield _has_length_factory(next(iter(lengths)))

    first_characters = {reading[0] for reading in readings}
    if len(first_characters) == 1:
        yield _starts_with_factory(first_characters.pop())

    last_characters = {reading[-1] for reading in readings}
    if len(last_characters) == 1:
        yield _ends_with_factory(last_characters.pop())

    strictly_contained_characters = reduce(
        set.intersection,
        ({*reading[1:-1]} for reading in readings),
    )
    for character in sorted(strictly_contained_characters):
        yield _strictly_contains_factory(character)

    shortest_length = min(map(len, readings))

    for index in range(shortest_length):
        characters = {reading[index] for reading in readings}
        if len(lengths) == 1:
            yield _has_at_position_factory(index, next(iter(lengths)), characters.pop())

    for index in range(1, shortest_length):
        characters = {reading[index] for reading in readings}
        if len(characters) == 1:
            yield _has_from_start_factory(index, characters.pop())

        characters = {reading[-1 - index] for reading in readings}
        if len(characters) == 1:
            yield _has_from_end_factory(index, characters.pop())


def _disambiguate_readings(readings: list[str], others: list[str]) -> str | None:
    """Return a representation of the disambiguation between readings and others."""
    if hiragana_to_katakana(readings[0]) == readings[0]:
        readings = [hiragana_to_katakana(reading) for reading in readings]
    else:
        readings = [katakana_to_hiragana(reading) for reading in readings]

    for predicate in _yield_predicates(readings):
        if not any(predicate(other) for other in others):
            return predicate.representation
    return None


def _disambiguate(entries: list[DictionaryEntry]) -> None:
    """Add data to disambiguate different readings of the same written word."""
    if len(entries) <= 1:
        return

    for i, entry in enumerate(entries):
        readings = entry.readings + entry.readings_unmatched
        others = [
            item
            for j, other in enumerate(entries)
            if i != j
            for item in other.readings + other.readings_unmatched
        ]
        disambiguation = _disambiguate_readings(readings, others)

        if disambiguation is None:
            error_message = f"No possible disambiguation found for '{entry.word}'"
            raise ValueError(error_message)

        entry.disambiguation = disambiguation


def disambiguate_indiscernible_entries(entries: list[DictionaryEntry]) -> None:
    """Add clarifications to entries with multiple possibilities for the same word."""
    by_word = defaultdict(list)
    for entry in entries:
        by_word[entry.word].append(entry)
    for keyed_entries in by_word.values():
        _disambiguate(keyed_entries)
