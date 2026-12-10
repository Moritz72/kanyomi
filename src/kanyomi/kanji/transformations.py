from enum import IntEnum
from typing import NamedTuple

from kanyomi.common import get_dakuten, get_handakuten

_DASH = "-"
_DOT = "."
_SMALL_TSU = "っ"
_NOMA = {"々", "〻"}
_GEMINATING_ENDINGS = {"つ", "ち", "く", "き"}
_GEMINATING_ENDINGS_OKURI = {"る", "つ", "く", "う"}
_DAKUTEN_YOTSUGANA = {"ち": "じ", "つ": "ず", "し": "ぢ", "す": "づ"}
_U_TO_E = {
    "う": "え",
    "く": "け",
    "ぐ": "げ",
    "す": "せ",
    "つ": "て",
    "ぬ": "ね",
    "ぶ": "べ",
    "む": "め",
    "る": "れ",
}
_U_TO_I = {
    "う": "い",
    "く": "き",
    "ぐ": "ぎ",
    "す": "し",
    "つ": "ち",
    "ぬ": "に",
    "ぶ": "び",
    "む": "み",
    "る": "り",
}


class ReadingTransformation(IntEnum):
    """Type of reading transformation."""

    DAKUTEN = 0
    HANDAKUTEN = 1
    SOKUON = 2
    DAKUTEN_YOTSUGANA = 3
    OKURI_BUSOKU = 4
    OKURI_SUGI = 5
    SPECIAL = 6
    IRREGULAR = 7


class KanjiReadingVariation(NamedTuple):
    """Variation of a reading."""

    reading: str
    stem: str
    transformations: set[ReadingTransformation]
    suffix: str = ""

    @property
    def size(self) -> tuple[int, ...]:
        """Sort key for how big the transformation is."""
        return tuple(sorted(self.transformations, reverse=True))

    def get_transformed(
        self, reading: str, transformation: ReadingTransformation
    ) -> KanjiReadingVariation:
        """Return a transformed version of the given instance."""
        return KanjiReadingVariation(
            reading, self.stem, self.transformations | {transformation}, self.suffix
        )


def resolve_noma(word: str) -> str:
    """Resolve all instances of '々' and '〻' in the given word."""
    for i, char in enumerate(word):
        if char in _NOMA:
            word = word[:i] + word[i - 1] + word[i + 1 :]
    return word


def split_okurigana(reading: str) -> tuple[str, str]:
    """Split the given reading into a stem and okurigana."""
    stem, _, okuri = reading.strip(_DASH).partition(_DOT)
    return stem, okuri


def get_variations(reading: str) -> list[KanjiReadingVariation]:
    """Return all variations of the given reading."""
    reading = reading.strip(_DASH)
    stem, okuri = split_okurigana(reading)
    dakuten = get_dakuten(stem[0])
    handakuten = get_handakuten(stem[0])
    dakuten_yotsugana = _DAKUTEN_YOTSUGANA.get(stem[0])

    variations = [KanjiReadingVariation(stem, stem, set())]

    transformation = {ReadingTransformation.OKURI_BUSOKU}
    variations.extend(
        KanjiReadingVariation(stem + okuri[: i + 1], stem, transformation)
        for i in range(len(okuri))
    )

    if okuri:
        transformation = {ReadingTransformation.OKURI_SUGI}
        variations.extend(
            KanjiReadingVariation(stem[:i], stem, transformation, stem[i:])
            for i in range(1, len(stem))
        )

    if okuri and okuri[-1] in _GEMINATING_ENDINGS_OKURI:
        transformed = stem + okuri[:-1] + _SMALL_TSU
        transformations = {
            ReadingTransformation.OKURI_BUSOKU,
            ReadingTransformation.SOKUON,
        }
        variations.append(KanjiReadingVariation(transformed, stem, transformations))

    if not okuri and len(stem) > 1 and stem[-1] in _GEMINATING_ENDINGS:
        transformed = stem[:-1] + _SMALL_TSU
        transformations = {ReadingTransformation.SOKUON}
        variations.append(KanjiReadingVariation(transformed, stem, transformations))

    if okuri and okuri[-1] in _U_TO_E:
        transformed_e = stem + okuri[:-1] + _U_TO_E[okuri[-1]]
        transformed_i = stem + okuri[:-1] + _U_TO_I[okuri[-1]]
        transformation = {ReadingTransformation.OKURI_BUSOKU}
        variations.append(KanjiReadingVariation(transformed_e, stem, transformation))
        variations.append(KanjiReadingVariation(transformed_i, stem, transformation))

    transformation = ReadingTransformation.DAKUTEN
    added = tuple(
        variation.get_transformed(dakuten + variation.reading[1:], transformation)
        for variation in variations
    )
    variations.extend(added)

    transformation = ReadingTransformation.HANDAKUTEN
    added = tuple(
        variation.get_transformed(handakuten + variation.reading[1:], transformation)
        for variation in variations
    )
    variations.extend(added)

    if dakuten_yotsugana is not None:
        transformation = ReadingTransformation.DAKUTEN_YOTSUGANA
        added = tuple(
            variation.get_transformed(
                dakuten_yotsugana + variation.reading[1:], transformation
            )
            for variation in variations
        )
        variations.extend(added)

    return sorted(variations, key=lambda variation: variation.size)
