from typing import NamedTuple, Protocol


class WordReadingPair(NamedTuple):
    """A (word, reading) pair."""

    word: str
    reading: str
    proper_noun: bool
    source: str


class Source(Protocol):
    """A source for (word, reading) pairs."""

    NAME: str

    def fetch(self) -> list[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
