import json
from collections import defaultdict

from kanyomi.aggregation.common import WordReadingsPair
from kanyomi.common import get_data, katakana_to_hiragana
from kanyomi.sources.common import WordReadingPair

_DASH = "ー"
_DASH_RESOLUTION = {"あ": "あ", "い": "い", "う": "う", "え": "い", "お": "う"}
_VOWEL_TO_KANA = {
    "あ": "ぁあかがさざただなはばぱまゃやらゎわ",
    "い": "ぃいきぎしじちぢにひびぴみり",
    "う": "ぅうくぐすずつづぬふぶぷむゅゆるゔ",
    "え": "ぇえけげせぜてでねへべぺめれ",
    "お": "ぉおこごそぞとどのほぼぽもょよろを",
}

_KANA_TO_VOWEL = {}
for _vowel, _chars in _VOWEL_TO_KANA.items():
    for _char in _chars:
        _KANA_TO_VOWEL[_char] = _vowel


_SELECTIVE_SPLIT_PATH = get_data("selective_splits.json")
_SELECTIVE_SPLITS: dict[tuple[str, tuple[str, ...]], list[list[str]]] = {
    (word, tuple(item["group"])): item["split"]
    for item in json.loads(_SELECTIVE_SPLIT_PATH.read_text())
    for word in item["words"]
}


def _resolve_dash(reading: str) -> str:
    """Resolve 'ー' to a suitable vowel."""
    result = []

    for char in reading:
        if char == _DASH and result and result[-1] in _KANA_TO_VOWEL:
            char = _DASH_RESOLUTION[_KANA_TO_VOWEL[result[-1]]]
        result.append(char)

    return "".join(result)


def _get_similarity(reading_1: str, reading_2: str) -> int:
    """Compute LCP + LCS for the given readings."""
    resolved_1 = _resolve_dash(reading_1)
    resolved_2 = _resolve_dash(reading_2)

    length_1 = len(reading_1)
    length_2 = len(reading_2)
    length_min = min(length_1, length_2)

    def is_equal(i: int, j: int) -> bool:
        """Check if the readings are equal at the given indices."""
        return reading_1[i] == reading_2[j] or resolved_1[i] == resolved_2[j]

    p = 0
    while p < length_min and is_equal(p, p):
        p += 1

    s = 0
    while s < length_min - p and is_equal(length_1 - 1 - s, length_2 - 1 - s):
        s += 1

    return p + s


def _is_similar(reading_1: str, reading_2: str) -> bool:
    """Check if the given readings are similar using LCP + LCS with a threshold."""
    length_1 = len(reading_1)
    length_2 = len(reading_2)
    length_average = (length_1 + length_2) // 2

    if length_1 == 1 and length_2 == 1:
        return True

    if {length_1, length_2} == {2, 3}:
        threshold = 2
    else:
        threshold = length_average / 2

    return _get_similarity(reading_1, reading_2) >= threshold


def _group_readings(word_readings: list[WordReadingPair]) -> list[WordReadingsPair]:
    """Group readings of the same word based on reading similarity."""
    word = word_readings[0].word
    by_key = defaultdict(list)

    for word_reading in dict.fromkeys(word_readings):
        by_key[katakana_to_hiragana(word_reading.reading)].append(word_reading)

    readings = list(by_key)
    parent = list(range(len(readings)))

    def get_root(x: int) -> int:
        """Group all elements in a chain to their root and return it."""
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]  # ty: ignore[unsound-assignment]
        return x  # ty: ignore[unsound-return]

    for i, reading_1 in enumerate(readings):
        for j, reading_2 in enumerate(readings[i + 1 :], start=i + 1):
            if _is_similar(reading_1, reading_2):
                parent[get_root(i)] = get_root(j)

    reading_groups = defaultdict(list)

    for i, reading in enumerate(readings):
        reading_groups[get_root(i)].append(reading)

    word_reading_groups = []

    for reading_group in reading_groups.values():
        key = (word, tuple(sorted(reading_group)))
        split = _SELECTIVE_SPLITS.get(key, [reading_group])

        word_reading_groups.extend(
            [item for reading in split_readings for item in by_key[reading]]
            for split_readings in split
        )

    return [
        WordReadingsPair.from_word_readings(word_reading)
        for word_reading in word_reading_groups
    ]


def get_grouped_readings(
    word_readings: list[WordReadingPair],
) -> list[WordReadingsPair]:
    """Group all readings of the same word based on reading similarity."""
    by_word = defaultdict(list)
    for word_reading in word_readings:
        by_word[word_reading.word].append(word_reading)
    return [
        word_reading
        for items in by_word.values()
        for word_reading in _group_readings(items)
    ]
