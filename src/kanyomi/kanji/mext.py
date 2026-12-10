import warnings
from collections import defaultdict
from typing import Any

import pdfplumber

from kanyomi.common import fetch_data
from kanyomi.kanji.common import KanjiReadingLevel

type MextItem = dict[str, KanjiReadingLevel]
type MextTable = dict[str, MextItem]
type Word = dict[str, Any]

_CACHE_FILE = "mext.pdf"
_PDF_URL = (
    "https://www.mext.go.jp/a_menu/shotou/new-cs/__icsFiles/afieldfile/"
    "2017/05/15/1385768.pdf"
)
_BLOCK_LOCATIONS = (70.6, 310.8, 551.0)
_MISSING_GLYPH_FIXES = {("七", "シツ"): "𠮟", ("七", "しかる"): "𠮟"}
_CIRCLE_COLUMNS = {
    KanjiReadingLevel.ELEMENTARY: 121.7,
    KanjiReadingLevel.MIDDLE: 162.0,
    KanjiReadingLevel.HIGH: 202.3,
}


def _is_appendix(words: list[Word]) -> bool:
    """Check if the given row starts the appendix."""
    return any(word["text"] == "付表１" for word in words)


def _parse_row(
    row: list[Word], *, x: float, current: str | None, table: MextTable
) -> str | None:
    """Parse the given row and add its contents to the table."""
    kanji = next((word["text"] for word in row if abs(word["x0"] - x) <= 3), None)
    if kanji is not None:
        current = kanji
        table.setdefault(current, {})

    text = next(
        (
            word["text"]
            for word in row
            if word["text"] != "○" and x + 40 < word["x0"] < x + 90
        ),
        None,
    )
    circles = [word for word in row if word["text"] == "○"]

    if text is None and not circles:
        return current
    if text is None or len(circles) != 1 or current is None:
        raise ValueError(f"Unexpected table row: {[word['text'] for word in row]}")

    offset = circles[0]["x0"] - x
    level = min(
        _CIRCLE_COLUMNS,
        key=lambda lv: abs(_CIRCLE_COLUMNS[lv] - offset),
    )
    owner = _MISSING_GLYPH_FIXES.get((current, text), current)
    table.setdefault(owner, {})[text] = level

    return current


def _parse_words(
    words: list[Word], *, current: str | None, table: MextTable
) -> str | None:
    """Parse the given page and add its contents to the table."""
    headers = [word["top"] for word in words if word["text"] == "小学校"]
    if not headers:
        return current

    body = [word for word in words if min(headers) + 3 < word["top"] < 530]

    for x in _BLOCK_LOCATIONS:
        block = [word for word in body if x - 3 <= word["x0"] < x + 235]

        rows = defaultdict(list[Word])
        for word in block:
            rows[round(word["top"])].append(word)

        for key in sorted(rows):
            current = _parse_row(rows[key], x=x, current=current, table=table)

    return current


def get_mext_table() -> MextTable:
    """Return all readings from the MEXT document with difficulty levels."""
    file_path = fetch_data(_PDF_URL, cache=_CACHE_FILE)

    table: MextTable = {}
    current: str | None = None

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            words = page.extract_words()
            if _is_appendix(words):
                break
            current = _parse_words(words, current=current, table=table)

    if not 2100 <= len(table) <= 2200:
        warnings.warn(f"Parsed {len(table)} kanji from the MEXT table (expected 2136)")
    return table
