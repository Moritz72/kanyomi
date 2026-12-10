from dataclasses import dataclass

from sqlalchemy import Engine


@dataclass(frozen=True)
class AppConfiguration:
    """Configuration of the app."""

    database_engine: Engine
