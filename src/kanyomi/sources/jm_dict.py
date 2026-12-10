import gzip
import random
import xml.etree.ElementTree as ET
from collections import defaultdict
from collections.abc import Iterator

from kanyomi.common import fetch_data
from kanyomi.sources.common import WordReadingPair

_CACHE_FILE = "jm_dict.gz"
_ZIP_URL = "http://ftp.edrdg.org/pub/Nihongo/JMdict_e.gz"
_COMMON_TAGS = {"news1", "ichi1", "spec1", "spec2", "gai1"}
_PROPER_NOUN_MISC = {
    "place name",
    "family or surname",
    "full name of a particular person",
    "given name or forename, gender not specified",
    "company name",
    "organization name",
    "product name",
    "work of art, literature, music, etc. name",
    "ship name",
    "unclassified name",
    "character",
    "deity",
    "fiction",
    "service",
}
_SEED = 0


def _is_common(element: ET.Element, tag: str) -> bool:
    """Check if the element his tagged as common."""
    return any(p.text in _COMMON_TAGS for p in element.iterfind(tag))


def _is_proper_noun(entry: ET.Element) -> bool:
    """Check if every sense of the entry is tagged as a proper noun."""
    seen_sense = False

    for sense in entry.iterfind("sense"):
        seen_sense = True
        if not any(m.text in _PROPER_NOUN_MISC for m in sense.iterfind("misc")):
            return False

    return seen_sense


class JmDictSource:
    """Pairs from JMdict."""

    NAME = "JMdict"

    def _get_items(self, entry: ET.Element) -> Iterator[tuple[WordReadingPair, bool]]:
        """Return the word readings of the given element."""
        readings = [
            (r_ele.findtext("reb"), {e.text for e in r_ele.iterfind("re_restr")})
            for r_ele in entry.iterfind("r_ele")
        ]
        is_proper = _is_proper_noun(entry)

        for k_ele in entry.iterfind("k_ele"):
            word = k_ele.findtext("keb")
            if word is None:
                continue
            is_common = _is_common(k_ele, "ke_pri")

            for reading, restricted_to in readings:
                if reading is None:
                    continue
                if restricted_to and word not in restricted_to:
                    continue
                yield WordReadingPair(word, reading, is_proper, self.NAME), is_common

    def fetch(self) -> list[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
        file_path = fetch_data(_ZIP_URL, cache=_CACHE_FILE)
        by_word = defaultdict(list)

        with gzip.open(file_path, "rb") as stream:
            for _, element in ET.iterparse(stream, events=("end",)):
                if element.tag != "entry":
                    continue
                for item in self._get_items(element):
                    by_word[item[0].word].append(item)
                element.clear()

        groups = list(by_word.values())
        random.Random(_SEED).shuffle(groups)

        entries = [item for group in groups for item in group]
        entries.sort(key=lambda item: not item[1])
        return [word_reading for word_reading, _ in entries]
