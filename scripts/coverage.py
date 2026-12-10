import sys
from collections import defaultdict

from sqlalchemy import and_, create_engine, select
from sqlalchemy.orm import Session

from kanyomi.app.database import question_data_sources, question_readings
from kanyomi.kanji import KanjiReader
from kanyomi.kanji.kanken import get_kanken_entries
from kanyomi.kanji.transformations import get_normalized, match_inflection


def _get_readings(sources: list[str], *, session: Session) -> dict[str, set[str]]:
    """Return all readings covered by the given sources."""
    qr, qds = question_readings, question_data_sources

    statement = (
        select(qr.c.kanji, qr.c.reading)
        .select_from(
            qr.join(
                qds,
                and_(qr.c.word == qds.c.word, qr.c.context == qds.c.context),
            )
        )
        .where(qds.c.data_source_name.in_(sources))
        .distinct()
    )

    readings_dict = defaultdict(set[str])
    for kanji, reading in session.execute(statement):
        readings_dict[kanji].add(reading)
    return dict(readings_dict)


if __name__ == "__main__":
    data_sources = sys.argv[1:]
    sqlite_engine = create_engine("sqlite:///kanyomi.db")

    with Session(sqlite_engine) as sqlite_session:
        db_readings = _get_readings(data_sources, session=sqlite_session)

    kanji_reader = KanjiReader()
    all_readings = {
        kanji: {get_normalized(item.reading) for item in readings}
        for kanji, readings in kanji_reader.get_dict().items()
    }

    coverage = {
        (kanji, reading): 0
        for kanji, readings in all_readings.items()
        for reading in readings
    }
    for kanji, readings in db_readings.items():
        for reading in readings:
            match = match_inflection(reading, readings=all_readings[kanji])
            if match is not None:
                coverage[(kanji, match)] += 1

    kanken_entries = get_kanken_entries()
    coverage_by_level = defaultdict(dict[tuple[str, str], int])
    for (kanji, reading), count in coverage.items():
        level = kanken_entries.get(kanji)
        coverage_by_level[level][(kanji, reading)] = count

    for level, cover in coverage_by_level.items():
        print([item for item, count in cover.items() if count == 0][:50])
        covered = sum(1 for count in cover.values() if count > 0)
        print(f"{level}: {covered}/{len(cover)}")
