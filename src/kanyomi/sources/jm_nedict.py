import gzip
import xml.etree.ElementTree as ET
from collections.abc import Iterator

from kanyomi.common import fetch_data
from kanyomi.sources.common import WordReadingPair

_CACHE_FILE = "jm_nedict.gz"
_ZIP_URL = "http://ftp.edrdg.org/pub/Nihongo/JMnedict.xml.gz"


class JmNedictSource:
    """Pairs from JMdneict (https://www.edrdg.org/jmdict/j_jmdict.html)."""

    NAME = "JMnedict"

    def _get_items(self, entry: ET.Element) -> Iterator[WordReadingPair]:
        """Return the word readings of the given element."""
        kanji = [k.findtext("keb") for k in entry.iterfind("k_ele")]

        for r_ele in entry.iterfind("r_ele"):
            reb = r_ele.findtext("reb")
            if not reb:
                continue
            if not kanji or r_ele.find("re_nokanji") is not None:
                continue

            restricted_to = {e.text for e in r_ele.iterfind("re_restr")}
            for keb in kanji:
                if keb and (not restricted_to or keb in restricted_to):
                    yield WordReadingPair(keb, reb)

    def fetch(self) -> Iterator[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
        file_path = fetch_data(_ZIP_URL, cache=_CACHE_FILE)

        with gzip.open(file_path, "rb") as stream:
            for _, element in ET.iterparse(stream, events=("end",)):
                if element.tag != "entry":
                    continue
                yield from self._get_items(element)
                element.clear()
