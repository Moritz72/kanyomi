from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from kanyomi.app.configuration import AppConfiguration


def _get_configuration(request: Request) -> AppConfiguration:
    """Return the app configuration."""
    return cast("AppConfiguration", request.app.state.configuration)


ConfigDep = Annotated[AppConfiguration, Depends(_get_configuration)]


def _get_session(config: ConfigDep) -> Iterator[Session]:
    """Return a session for the database."""
    with Session(config.database_engine) as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


SessionDep = Annotated[Session, Depends(_get_session)]
