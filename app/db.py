import time
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, String, Text, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from app import config


class Base(DeclarativeBase):
    pass


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255))
    s3_key: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    word_count: Mapped[int | None]
    top_words: Mapped[list | None] = mapped_column(JSON)
    sentiment: Mapped[str | None] = mapped_column(String(10))
    summary: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


engine = create_engine(config.database_url(), pool_pre_ping=True)
Session = sessionmaker(engine, expire_on_commit=False)


def init_db(retries: int = 10):
    """Create tables, retrying while the database starts or another task creates them."""
    for attempt in range(retries):
        try:
            Base.metadata.create_all(engine)
            return
        except SQLAlchemyError:
            if attempt == retries - 1:
                raise
            time.sleep(3)
