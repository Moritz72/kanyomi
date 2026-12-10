from kanyomi.sources import IrregularSource, JmDictSource
from kanyomi.sources.common import WordReadingPair


def get_word_reading_collection() -> list[WordReadingPair]:
    """Return all word readings from all available sources."""
    sources = [IrregularSource(), JmDictSource()]
    return [word_reading for source in sources for word_reading in source.fetch()]
