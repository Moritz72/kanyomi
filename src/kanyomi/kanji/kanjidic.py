import gzip
import xml.etree.ElementTree as ET

from kanyomi.common import fetch_data
from kanyomi.kanji.common import KanjiReadingType

type KanjidicReading = tuple[str, KanjiReadingType]
type KanjidicTable = dict[str, list[KanjidicReading]]

_CACHE_FILE = "kanjidic2.xml.gz"
_ZIP_URL = "https://www.edrdg.org/kanjidic/kanjidic2.xml.gz"


def _parse_entry(element: ET.Element) -> list[KanjidicReading]:
    """Parse the given dictionary entry."""
    readings: list[KanjidicReading] = []

    for reading in element.iterfind("reading_meaning/rmgroup/reading"):
        if reading.text is None:
            continue

        match reading.get("r_type"):
            case "ja_on":
                readings.append((reading.text, KanjiReadingType.ON))
            case "ja_kun":
                readings.append((reading.text, KanjiReadingType.ON))

    return readings


def get_kanjidic_table() -> KanjidicTable:
    """Return all readings from the Kanjidic2."""
    file_path = fetch_data(_ZIP_URL, cache=_CACHE_FILE)
    table: KanjidicTable = {}

    with gzip.open(file_path, "rb") as f:
        for _, element in ET.iterparse(f, events=("end",)):
            if element.tag != "character":
                continue
            kanji = element.findtext("literal")
            table[kanji] = _parse_entry(element)
            element.clear()

    return table
