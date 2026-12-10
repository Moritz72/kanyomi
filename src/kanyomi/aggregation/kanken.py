import unicodedata
from collections.abc import Iterator
from enum import StrEnum

import pdfplumber
import regex
from pdfplumber.page import Page

from kanyomi.common import KANJI_REGEX, fetch_data

type Cell = tuple[float, float, float, float]

_CACHE_FILE = "kanken.pdf"
_PDF_URL = (
    "https://www.kanken.or.jp/kanken/outline/data/"
    "outline_degree_national_list20200217.pdf"
)
_LEVEL_REGEX = r"(準?\d{1,2})\s*級"
_JIS_1_START = 16
_JIS_1_END = 48
_JIS_2_START = 48
_JIS_2_END = 85


class KankenLevel(StrEnum):
    """Kanken level."""

    IKKYUU = "1級"
    JUN_IKKYUU = "準1級"
    NIKYUU = "2級"
    JUN_NIKYUU = "準2級"
    SANKYUU = "3級"
    YONKYUU = "4級"
    GOKYUU = "5級"
    ROKKYUU = "6級"
    NANAKYUU = "7級"
    HAKKYUU = "8級"
    KYUUKYUU = "9級"
    JUKKYUU = "10級"


def _get_jis_kanji(ku_start: int, ku_end: int) -> set[str]:
    """Return the kanji in the given range."""
    kanji = set()

    for ku in range(ku_start, ku_end):
        for ten in range(1, 95):
            encoded = bytes([ku + 0xA0, ten + 0xA0])
            try:
                char = encoded.decode("euc_jp")
                kanji.add(char)
            except UnicodeDecodeError:
                continue

    return kanji


def _get_page_level(page: Page) -> KankenLevel | None:
    """Return the Kanken level of the given page."""
    header = page.crop((0, 0, page.width, 110)).extract_text() or ""
    normalized = unicodedata.normalize("NFKC", header).replace("級別", "")
    match = regex.search(_LEVEL_REGEX, normalized)

    if match is None:
        return None
    return KankenLevel(match.group(1) + "級")


def _get_columns(cells: list[Cell], tolerance: int = 3) -> Iterator[Cell]:
    """Return the columns top-to-bottom, right-to-left."""
    columns: list[tuple[float, list[Cell]]] = []

    for column in sorted(cells, key=lambda c: -c[0]):
        if columns and abs(columns[-1][0] - column[0]) < tolerance:
            columns[-1][1].append(column)
        else:
            columns.append((column[0], [column]))

    for _, column in columns:
        yield from sorted(column, key=lambda c: c[1])


def get_kanken_entries() -> dict[str, KankenLevel]:
    """Return all Kanken kanji with their respective levels."""
    file_path = fetch_data(_PDF_URL, cache=_CACHE_FILE)
    entries = {}

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            tables = page.find_tables()
            if not tables:
                continue

            level = _get_page_level(page)
            if level is None:
                continue

            table = max(tables, key=lambda t: len(t.cells))

            for column in _get_columns(table.cells):
                text = page.crop(column).extract_text() or ""
                chars = regex.findall(KANJI_REGEX, text)
                for char in chars:
                    entries[char] = level

    jis_1 = _get_jis_kanji(_JIS_1_START, _JIS_1_END).difference(entries)
    entries |= dict.fromkeys(jis_1, KankenLevel.JUN_IKKYUU)
    jis_2 = _get_jis_kanji(_JIS_2_START, _JIS_2_END).difference(entries)
    entries |= dict.fromkeys(jis_2, KankenLevel.IKKYUU)

    return entries
