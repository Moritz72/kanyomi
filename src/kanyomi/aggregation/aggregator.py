import logging
from collections import defaultdict

from kanyomi.aggregation.collection import get_word_reading_collection
from kanyomi.aggregation.common import DictionaryEntry
from kanyomi.aggregation.disambiguation import disambiguate_indiscernible_entries
from kanyomi.aggregation.grouping import get_grouped_readings
from kanyomi.aggregation.selection import get_entry_selection
from kanyomi.aggregation.validation import validate_word_readings
from kanyomi.kanji import KanjiReader
from kanyomi.kanji.transformations import ReadingTransformation
from kanyomi.sources import IrregularSource
from kanyomi.sources.common import WordReadingPair

logging.basicConfig(
    filename="kanyomi.log", level=logging.INFO, format="%(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def _count_by_source(word_readings: list[WordReadingPair]) -> dict[str, int]:
    """Return the total number of word readings per source."""
    counts = defaultdict(int)

    for word_reading in word_readings:
        counts[word_reading.source] += 1

    return dict(counts)


def _is_irregular_conflict(entry: DictionaryEntry) -> bool:
    """Check whether a match contains both regular and irregular readings."""
    has_irregular = IrregularSource.NAME in entry.sources
    has_regular = any(
        all(
            ReadingTransformation.IRREGULAR not in kanji_match.reading.transformations
            for kanji_match in reading_match
        )
        for reading_match in entry.reading_matches
    )
    return has_irregular and has_regular


def aggregate(
    *, word_length_max: int = 5, selection_bucket_max: int = 3
) -> list[DictionaryEntry]:
    """Fetch, validate, merge and conflict-resolve all readings."""
    reader = KanjiReader()

    collected_items = get_word_reading_collection()

    collected_total = len(collected_items)
    by_source_collect = _count_by_source(collected_items)
    for source, count in by_source_collect.items():
        message = "[Collection] Gathered %s items from %s"
        logger.info(message, count, source)
    message = "[Collection] Gathered %s items in total"
    logger.info(message, collected_total)

    validated_items = validate_word_readings(
        collected_items, max_length=word_length_max
    )

    validated_total = len(validated_items)
    invalid_percentage = round(100 - validated_total / collected_total * 100, 1)
    by_source_validate = _count_by_source(validated_items)
    for source, count in by_source_validate.items():
        collected = by_source_collect[source]
        invalid_by_source_percentage = round(100 - count / collected * 100, 1)
        message = "[Validation] Removed %s (%s%%) items from %s as invalid"
        logger.info(message, collected - count, invalid_by_source_percentage, source)
    message = "[Validation] Removed %s (%s%%) items in total"
    logger.info(message, collected_total - validated_total, invalid_percentage)

    grouped_items = get_grouped_readings(validated_items)

    grouped_total = len(grouped_items)
    readings_total = sum(len(item.readings) for item in grouped_items)
    message = "[Grouping] Combined %s items into %s distinct entries with %s readings"
    logger.info(message, validated_total, grouped_total, readings_total)

    entries = [
        DictionaryEntry.from_word_readings(item, reader=reader)
        for item in grouped_items
    ]

    total_entries = len(entries)
    matched = sum(bool(entry.reading_matches) for entry in entries)
    percentage = round(matched / total_entries * 100, 1)
    message = "[Matching] Generated matchings for %s (%s%%) entries"
    logger.info(message, matched, percentage)
    irregular_conflicts = sum(_is_irregular_conflict(entry) for entry in entries)
    if irregular_conflicts > 0:
        message = "[Matching] Found %s entries with conflicts on irregular readings"
        logger.warning(message, irregular_conflicts)

    disambiguate_indiscernible_entries(entries)

    disambiguations = sum(bool(entry.disambiguation) for entry in entries)
    percentage = round(disambiguations / total_entries * 100, 1)
    message = "[Disambiguation] Added disambiguations to %s (%s%%) entries"
    logger.info(message, disambiguations, percentage)

    selected = get_entry_selection(
        entries, reader=reader, bucket_max=selection_bucket_max
    )

    total_selected = len(selected)
    message = "[Selection] Selected %s entries"
    logger.info(message, total_selected)

    return selected
