import re

from kanyomi.common import fetch_data
from kanyomi.sources.common import WordReadingPair

_BASE_URL = (
    "https://raw.githubusercontent.com/google/mozc/master/src/data/dictionary_oss"
)
_HIRAGANA = re.compile(r"^[\u3041-\u3096ー]+$")
_FILES = 10

# Top-level POS categories that are never useful for a vocabulary quiz.
_SKIP_POS1 = {"記号", "BOS/EOS", "フィラー", "その他", "助詞", "助動詞", "接頭詞"}
# Second-level categories to skip. 固有名詞 is intentionally NOT here anymore.
_SKIP_POS2 = {"数", "接尾", "非自立", "特殊", "接続詞的", "助数詞"}
# Only dictionary forms; "*" = not inflectable. Drops 連用形, 未然形, ...
_KEEP_CONJUGATION = {"*", "基本形"}


def _allowed_pos_ids() -> dict[str, bool]:
    """Map each usable POS id to whether it is a proper noun."""
    allowed = {}
    file_path = fetch_data(f"{_BASE_URL}/id.def", cache="mozc_def.txt")

    for line in file_path.read_text().splitlines():
        pos_id, _, pos = line.partition(" ")
        fields = pos.split(",")
        if fields[0] in _SKIP_POS1:
            continue
        if len(fields) > 1 and fields[1] in _SKIP_POS2:
            continue
        if len(fields) > 5 and fields[5] not in _KEEP_CONJUGATION:
            continue
        allowed[pos_id] = len(fields) > 1 and fields[1] == "固有名詞"
    return allowed


class MozcSource:
    """Words from the Mozc OSS dictionary, most frequent first."""

    NAME = "Mozc"

    def fetch(self) -> list[WordReadingPair]:
        """Fetch (word, readings, proper_noun) entries, most frequent first."""
        allowed = _allowed_pos_ids()
        entries: dict[str, dict[tuple[str, bool], int]] = {}

        for i in range(_FILES):
            file_path = fetch_data(
                f"{_BASE_URL}/dictionary0{i}.txt", cache=f"mozc_{i}.txt"
            )

            for line in file_path.read_text().splitlines():
                fields = line.split("\t")
                if len(fields) != 5:  # noqa: PLR2004
                    continue
                reading, left_id, _, cost, word = fields
                if left_id not in allowed or not _HIRAGANA.match(reading):
                    continue
                key = (reading, allowed[left_id])
                by_reading = entries.setdefault(word, {})
                by_reading[key] = min(int(cost), by_reading.get(key, int(cost)))

        ranked: list[tuple[int, WordReadingPair]] = []
        for word, by_reading in entries.items():
            # If a word is also a common word (桜), ignore its name readings.
            if any(not proper for _, proper in by_reading):
                by_reading = {k: c for k, c in by_reading.items() if not k[1]}
            sorted_readings = sorted(by_reading.items(), key=lambda kv: kv[1])
            readings = [reading for (reading, _), _ in sorted_readings]
            proper = all(p for (_, p), _ in sorted_readings)
            ranked.append(
                (sorted_readings[0][1], WordReadingPair(word, readings, proper))
            )

        ranked.sort(key=lambda t: t[0])
        return [wr for _, wr in ranked]
