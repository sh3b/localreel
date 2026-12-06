from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker


class HealthView:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def database_answers(self) -> bool:
        try:
            with self._session_factory() as session:
                session.execute(select(1))
        except OperationalError:
            return False
        return True
