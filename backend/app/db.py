import os
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, create_engine
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./sysmap.db")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# JSONB on Postgres, plain JSON elsewhere (lets you run locally with SQLite)
JsonType = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    pass


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    questionnaire_id: Mapped[str] = mapped_column(String(100), index=True)
    questionnaire_version: Mapped[int] = mapped_column(Integer)
    system_name: Mapped[str] = mapped_column(String(200), index=True)
    answers: Mapped[dict] = mapped_column(JsonType)      # raw answers, untouched
    normalized: Mapped[dict] = mapped_column(JsonType)   # common model
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Team(Base):
    """A team that owns systems. Kept in the app, apart from the questionnaires."""
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class System(Base):
    """A system's settings that are not answers: for now, the team that owns it.
    The name is the same text as submissions.system_name. A system with no row here has no team."""
    __tablename__ = "systems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    team_id: Mapped[Optional[int]] = mapped_column(ForeignKey("teams.id"), nullable=True, index=True)


def init_db():
    # v1 shortcut. Replace with Alembic migrations before real use.
    Base.metadata.create_all(engine)
