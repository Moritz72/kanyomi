# ty: ignore[unsound-assignment]

from sqlalchemy import (
    Enum as SAEnum,
    ForeignKey,
    Text,
    UniqueConstraint,
)
from sqlalchemy.ext.associationproxy import AssociationProxy, association_proxy
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for database models."""


class DictionaryEntry(Base):
    __tablename__ = "dictionary_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    word: Mapped[str] = mapped_column(Text, index=True)
    disambiguation: Mapped[str | None] = mapped_column(Text)

    readings: Mapped[list[EntryReading]] = relationship(
        back_populates="entry",
        order_by=lambda: EntryReading.position,
    )

    unmatched_readings: Mapped[list[UnmatchedReading]] = relationship(
        back_populates="entry",
        order_by=lambda: UnmatchedReading.position,
    )

    source_rows: Mapped[set[EntrySource]] = relationship(back_populates="entry")

    sources: AssociationProxy[set[str]] = association_proxy(
        "source_rows",
        "source",
        creator=lambda source: EntrySource(source=source),
    )


class EntryReading(Base):
    __tablename__ = "entry_readings"
    __table_args__ = (UniqueConstraint("entry_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("dictionary_entries.id"))

    position: Mapped[int]
    reading: Mapped[str] = mapped_column(Text)

    entry: Mapped[DictionaryEntry] = relationship(back_populates="readings")

    matches: Mapped[list[KanjiReadingMatch]] = relationship(
        back_populates="entry_reading",
        order_by=lambda: KanjiReadingMatch.position,
    )


class UnmatchedReading(Base):
    __tablename__ = "unmatched_readings"
    __table_args__ = (UniqueConstraint("entry_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("dictionary_entries.id"))

    position: Mapped[int]
    reading: Mapped[str] = mapped_column(Text)

    entry: Mapped[DictionaryEntry] = relationship(back_populates="unmatched_readings")


class KanjiReadingMatch(Base):
    __tablename__ = "kanji_reading_matches"
    __table_args__ = (UniqueConstraint("entry_reading_id", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_reading_id: Mapped[int] = mapped_column(ForeignKey("entry_readings.id"))

    position: Mapped[int]
    kanji: Mapped[str] = mapped_column(Text)

    reading: Mapped[str] = mapped_column(Text)
    stem: Mapped[str] = mapped_column(Text)
    suffix: Mapped[str] = mapped_column(Text, default="")

    entry_reading: Mapped[EntryReading] = relationship(back_populates="matches")

    transformation_rows: Mapped[set[MatchTransformation]] = relationship(
        back_populates="match",
    )

    transformations: AssociationProxy[set[ReadingTransformation]] = association_proxy(
        "transformation_rows",
        "transformation",
        creator=lambda transformation: MatchTransformation(
            transformation=transformation
        ),
    )


class MatchTransformation(Base):
    __tablename__ = "match_transformations"

    match_id: Mapped[int] = mapped_column(
        ForeignKey("kanji_reading_matches.id"),
        primary_key=True,
    )
    transformation: Mapped[ReadingTransformation] = mapped_column(
        SAEnum(ReadingTransformation, native_enum=False),
        primary_key=True,
    )

    match: Mapped[KanjiReadingMatch] = relationship(
        back_populates="transformation_rows"
    )


class EntrySource(Base):
    __tablename__ = "entry_sources"

    entry_id: Mapped[int] = mapped_column(
        ForeignKey("dictionary_entries.id"),
        primary_key=True,
    )
    source: Mapped[str] = mapped_column(Text, primary_key=True)

    entry: Mapped[DictionaryEntry] = relationship(back_populates="source_rows")
