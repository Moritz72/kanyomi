import csv
import io
import zipfile
from collections.abc import Iterator

from kanyomi.common import fetch_data
from kanyomi.sources.common import WordReadingPair

# Check http://sudachi.s3-website-ap-northeast-1.amazonaws.com/sudachidict-raw/
# for the latest release and bump this when needed.
_VERSION = "20261015"
_BASE_URL = f"https://d2ej7fkh96fzlu.cloudfront.net/sudachidict-raw/{_VERSION}"

# The full dictionary is the union of these three lexicons.
_LEXICONS = ("small", "core", "notcore")

# Column indices in the Sudachi lexicon CSV format.
_COL_SURFACE = 4  # surface form, as displayed (not the normalized trie key)
_COL_POS1 = 5
_COL_POS2 = 6  # 固有名詞 / 普通名詞 / ...
_COL_POS3 = 7  # 人名 / 地名 / 一般 ...
_COL_CONJ_FORM = 10  # conjugation form (活用形), "*" if not conjugating
_COL_READING = 11  # katakana reading
_COL_SPLIT = 14  # A / B / C

_SKIP_POS = {"補助記号", "空白"}  # symbols, whitespace

# Conjugation forms worth keeping: non-conjugating words and the dictionary form.
# Sudachi lists most lemmas of conjugating words as 連体形-一般, some as 終止形-一般.
# Anything else (未然形, 連用形-促音便, 仮定形, ...) is an inflected stem, e.g. だっ.
_KEEP_CONJ_FORMS = {"*", "終止形-一般", "連体形-一般"}

# Katakana (ァ-ヶ) -> hiragana (ぁ-ゖ).
_KATA_TO_HIRA = {c: c - 0x60 for c in range(0x30A1, 0x30F7)}


def _to_hiragana(text: str) -> str:
    return text.translate(_KATA_TO_HIRA)


class SudachiDictSource:
    """Pairs from SudachiDict (https://github.com/WorksApplications/SudachiDict)."""

    NAME = "SudachiDict"

    def _read_lexicon(self, name: str) -> Iterator[WordReadingPair]:
        """Yield the word readings of a single lexicon zip."""
        file_path = fetch_data(
            f"{_BASE_URL}/{name}_lex.zip", cache=f"sudachi_{name}_lex_{_VERSION}.zip"
        )

        with zipfile.ZipFile(file_path) as archive:
            csv_name = next(n for n in archive.namelist() if n.endswith(".csv"))
            with archive.open(csv_name) as raw:
                text = io.TextIOWrapper(raw, encoding="utf-8", newline="")
                for row in csv.reader(text):
                    if len(row) <= _COL_READING:
                        continue
                    if row[_COL_POS1] in _SKIP_POS:
                        continue
                    if (
                        row[_COL_POS2] == "固有名詞" and row[_COL_POS3] != "地名"
                    ):  # drop people, characters, works, companies
                        continue
                    if row[_COL_CONJ_FORM] not in _KEEP_CONJ_FORMS:
                        continue
                    if row[_COL_SPLIT] == "C":  # drop long compound units (鬼首発電所…)
                        continue

                    word = row[_COL_SURFACE]
                    reading = _to_hiragana(row[_COL_READING])
                    if not word or not reading:
                        continue

                    yield WordReadingPair(word, reading)

    def fetch(self) -> Iterator[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
        for name in _LEXICONS:
            yield from self._read_lexicon(name)
