from sqlalchemy import create_engine, insert
from sqlalchemy.engine import Engine

from kanyomi.app.database import (
    Base,
    DataSource,
    Question,
    Reading,
    question_data_sources,
    question_readings,
)
from kanyomi.common import is_kanji
from kanyomi.kanji import KanjiReader
from kanyomi.kanji.common import ReadingItem
from kanyomi.kanji.kanken import KankenLevel, get_kanken_entries
from kanyomi.kanji.transformations import get_normalized, get_variations
from kanyomi.sources import (
    JmDictSource,
    JmNedictSource,
    MozcSource,
    SkkSource,
    SudachiDictSource,
)
from kanyomi.sources.aggregator import AggregatedReading, Aggregator
from kanyomi.sources.common import Source

_KANKEN_TO_RATING = {
    None: 2800,
    KankenLevel.IKKYUU: 2500,
    KankenLevel.JUN_IKKYUU: 2300,
    KankenLevel.NIKYUU: 2100,
    KankenLevel.JUN_NIKYUU: 1900,
    KankenLevel.SANKYUU: 1750,
    KankenLevel.YONKYUU: 1600,
    KankenLevel.GOKYUU: 1450,
    KankenLevel.ROKKYUU: 1325,
    KankenLevel.NANAKYUU: 1225,
    KankenLevel.HAKKYUU: 1150,
    KankenLevel.KYUUKYUU: 1075,
    KankenLevel.JUKKYUU: 1000,
}


def _get_rating(question: AggregatedReading, *, kanken: dict[str, KankenLevel]) -> int:
    """Return an initial difficulty rating for the given question."""
    if sum(1 for char in question.word if is_kanji(char)) == 0:
        print(question)
        return 2800
    return max(
        _KANKEN_TO_RATING[kanken.get(char)] for char in question.word if is_kanji(char)
    )


def _get_deduplicated_items(items: list[ReadingItem]) -> set[str]:
    """Return the normalized, deduplicated list of items."""
    return {
        variation
        for item in items
        for variation in get_variations(get_normalized(item.reading))
    }


def _write_sources(sources: list[Source], *, engine: Engine) -> None:
    """Write the full sources table."""
    rows = [{"name": source.NAME} for source in sources]

    with engine.begin() as connection:
        connection.execute(insert(DataSource), rows)


def _write_readings(table: dict[str, list[ReadingItem]], *, engine: Engine) -> None:
    """Write the full readings table."""
    rows = [
        {"kanji": kanji, "reading": item}
        for kanji, items in table.items()
        for item in _get_deduplicated_items(items)
    ]

    with engine.begin() as connection:
        connection.execute(insert(Reading), rows)


def _write_questions(
    aggregated: list[AggregatedReading],
    *,
    reader: KanjiReader,
    kanken: dict[str, KankenLevel],
    engine: Engine,
) -> None:
    """Write the questions table and the joins to data sources and readings."""
    question_rows: list[dict] = []
    source_rows: list[dict] = []
    reading_rows: list[dict] = []

    for entry in aggregated:
        matched = reader.match_reading(entry.word, entry.reading)
        if matched is None:
            print(entry)
            continue

        key = {"word": entry.word, "context": entry.context}
        rating = _get_rating(entry, kanken=kanken)
        question_rows.append({**key, "reading": entry.reading, "rating": rating})
        source_rows.extend({**key, "data_source_name": name} for name in entry.sources)

        pairs = {(kanji, reading) for kanji, reading in matched}
        reading_rows.extend(
            {**key, "kanji": kanji, "reading": reading} for kanji, reading in pairs
        )

    with engine.begin() as connection:
        if question_rows:
            connection.execute(insert(Question), question_rows)
        if source_rows:
            connection.execute(insert(question_data_sources), source_rows)
        if reading_rows:
            connection.execute(insert(question_readings), reading_rows)


if __name__ == "__main__":
    sqlite_engine = create_engine("sqlite:///kanyomi.db")
    data_sources: list[Source] = [
        JmDictSource(),
        JmNedictSource(),
        MozcSource(),
        SkkSource(),
        SudachiDictSource(),
    ]
    kanji_reader = KanjiReader()
    kanken_entires = get_kanken_entries()
    aggregator = Aggregator(data_sources)

    Base.metadata.create_all(sqlite_engine)
    _write_sources(data_sources, engine=sqlite_engine)
    _write_readings(kanji_reader.get_dict(), engine=sqlite_engine)
    _write_questions(
        list(aggregator.aggregate()),
        reader=kanji_reader,
        kanken=kanken_entires,
        engine=sqlite_engine,
    )
