from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from server.models import Base
from server.settings import ServerSettings


class CentralDatabase:
    def __init__(self, settings: ServerSettings):
        self.settings = settings
        connect_args = {}
        if settings.database_url.startswith("sqlite"):
            connect_args = {"check_same_thread": False, "timeout": 10}
            self._preparar_carpeta_sqlite(settings.database_url)
        self.engine: Engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            future=True,
            connect_args=connect_args,
        )
        self.SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False, future=True)

    @staticmethod
    def _preparar_carpeta_sqlite(database_url: str) -> None:
        prefijo = "sqlite:///"
        if not database_url.startswith(prefijo):
            return
        ruta = Path(database_url[len(prefijo):])
        ruta.parent.mkdir(parents=True, exist_ok=True)

    def initialize(self) -> None:
        Base.metadata.create_all(self.engine)

    def ping(self) -> bool:
        try:
            with self.engine.connect() as con:
                con.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    @contextmanager
    def session(self) -> Iterator[Session]:
        db = self.SessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
