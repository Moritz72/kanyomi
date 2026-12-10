from kanyomi.aggregation.common import DictionaryEntry
from kanyomi.kanji import KanjiReader
from kanyomi.kanji.transformations import (
    ReadingTransformation,
    get_variations,
)
from kanyomi.sources.irregular import IrregularSource

type Buckets = dict[tuple[str, str], list[DictionaryEntry]]


def _add_word(entry: DictionaryEntry, *, buckets: Buckets, bucket_max: int) -> None:
    """Add a word to the most suitable bucket."""
    if len(entry.reading_matches) == 0:
        return
    reading_match = entry.reading_matches[0]

    for kanji_match in reading_match:
        if ReadingTransformation.IRREGULAR in kanji_match.reading.transformations:
            continue

        for kanji in kanji_match.kanji:
            bucket = buckets.get((kanji, kanji_match.reading.reading))

            if bucket is None or len(bucket) >= bucket_max:
                continue

            bucket.append(entry)
            return


def get_entry_selection(
    entries: list[DictionaryEntry], *, reader: KanjiReader, bucket_max: int
) -> list[DictionaryEntry]:
    """Select a subset of the given words."""
    buckets: Buckets = {
        (kanji, variation.reading): []
        for kanji, items in reader.get_dict().items()
        for item in items
        for variation in get_variations(item.reading)
    }

    for entry in entries:
        _add_word(entry, buckets=buckets, bucket_max=bucket_max)

    selection = [entry for bucket in buckets.values() for entry in bucket]
    selection.extend(
        entry for entry in entries if IrregularSource.NAME in entry.sources
    )

    return selection
