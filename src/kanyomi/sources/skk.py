import re
from collections.abc import Iterator
from pathlib import Path

from kanyomi.common import fetch_data
from kanyomi.sources.common import WordReadingPair

_BASE_URL = "https://raw.githubusercontent.com/skk-dev/dict/master"

# Dictionary files to load. All use the same format.
_DICTS = ("SKK-JISYO.L", "SKK-JISYO.law")
_DICTS_PROPER = (
    "SKK-JISYO.jinmei",
    "SKK-JISYO.geo",
    "SKK-JISYO.station",
    "SKK-JISYO.propernoun",
)

_CODING = re.compile(rb"coding:\s*([\w-]+)")
_HIRAGANA = re.compile(r"^[\u3041-\u3096ー]+$")


def _decode(raw: bytes) -> str:
    """Decode a dictionary file using the coding declared in its header."""
    match = _CODING.search(raw[:200])
    encoding = match.group(1).decode("ascii").lower() if match else "euc-jp"
    if encoding in ("euc-jp", "euc_jp", "euc-jisx0213"):
        # Superset of EUC-JP; some entries use JIS X 0213 characters.
        encoding = "euc_jisx0213"
    return raw.decode(encoding, errors="replace")


def _parse_line(line: str) -> Iterator[tuple[str, str]]:
    """Yield the word readings of a single dictionary line."""
    if not line or line.startswith(";"):
        return

    reading, _, candidates = line.partition(" ")

    # Rejects okuri-ari entries (reading ends with a latin letter),
    # numeric entries ("#"), and anything that isn't plain hiragana.
    if not _HIRAGANA.match(reading):
        return

    for candidate in candidates.split("/"):
        # Strip the ";annotation" suffix.
        word = candidate.partition(";")[0].strip()
        if not word or word[0] in "([":  # lisp expressions / okurigana blocks
            continue
        if len(word) == 1:
            continue
        yield word, reading


def _read_dict(name: str) -> Iterator[tuple[str, str]]:
    """Yield the word readings of a single dictionary file."""
    file_path = fetch_data(f"{_BASE_URL}/{name}", cache=name)
    text = _decode(Path(file_path).read_bytes())

    for line in text.splitlines():
        yield from _parse_line(line)


def _collect(names: tuple[str, ...]) -> dict[str, list[str]]:
    """Group readings by word, deduplicated, in first-seen order."""
    readings: dict[str, list[str]] = {}
    for name in names:
        for word, reading in _read_dict(name):
            word_readings = readings.setdefault(word, [])
            if reading not in word_readings:
                word_readings.append(reading)
    return readings


class SkkSource:
    """Pairs from the SKK dictionaries (https://github.com/skk-dev/dict)."""

    NAME = "SKK"

    def fetch(self) -> list[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
        common = _collect(_DICTS)
        proper = _collect(_DICTS_PROPER)

        result = [
            WordReadingPair(w, r, proper_noun=False)
            for w, r in common.items()
            if w not in proper
        ]
        result.extend(
            WordReadingPair(w, r, proper_noun=True) for w, r in proper.items()
        )
        return result
