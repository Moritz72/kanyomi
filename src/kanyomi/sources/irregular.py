import json

from kanyomi.common import get_data
from kanyomi.sources.common import WordReadingPair


class IrregularSource:
    """Irregular readings from a file."""

    NAME = "Irregular"

    def fetch(self) -> list[WordReadingPair]:
        """Fetch a list of (word, reading) pairs."""
        irregular_readings_data = get_data("irregular_readings.json").read_text()
        irregular_readings_json = json.loads(irregular_readings_data)
        return [
            WordReadingPair(k, item["reading"], False, self.NAME)
            for k, v in irregular_readings_json.items()
            for item in v
        ]
