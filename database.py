"""SQLAlchemy models and PostgreSQL repository helpers."""
import os
from datetime import UTC, datetime

from dotenv import load_dotenv
from sqlalchemy import (
    JSON,
    DateTime,
    Integer,
    String,
    create_engine,
    delete,
    select,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Add it to your .env file.")
if not DATABASE_URL.startswith("postgresql+pg8000"):
    raise RuntimeError("DATABASE_URL must use postgresql+pg8000.")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(
    bind=engine, class_=Session, autoflush=False, expire_on_commit=False
)


class Base(DeclarativeBase):
    pass


class DocumentRecord(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ChatRecord(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(String, nullable=False)
    sources: Mapped[list[dict]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


def init_db():
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE documents "
                "ADD COLUMN IF NOT EXISTS file_hash VARCHAR(64)"
            )
        )


def list_document_records():
    with SessionLocal() as session:
        records = session.scalars(
            select(DocumentRecord).order_by(DocumentRecord.name)
        ).all()
        return [
            {"name": record.name, "chunk_count": record.chunk_count}
            for record in records
        ]


def upsert_document(name, chunk_count, file_hash):
    with SessionLocal() as session:
        record = session.scalar(
            select(DocumentRecord).where(DocumentRecord.name == name)
        )
        if record:
            record.chunk_count = chunk_count
            record.file_hash = file_hash
        else:
            session.add(
                DocumentRecord(
                    name=name,
                    chunk_count=chunk_count,
                    file_hash=file_hash,
                )
            )
        session.commit()


def get_document_by_hash(file_hash):
    with SessionLocal() as session:
        record = session.scalar(
            select(DocumentRecord).where(DocumentRecord.file_hash == file_hash)
        )
        if not record:
            return None
        return {"name": record.name, "chunk_count": record.chunk_count}


def delete_document_record(name):
    with SessionLocal() as session:
        session.execute(
            delete(DocumentRecord).where(DocumentRecord.name == name)
        )
        session.commit()


def list_chat_history_records():
    with SessionLocal() as session:
        records = session.scalars(
            select(ChatRecord).order_by(ChatRecord.id)
        ).all()
        return [
            {
                "role": record.role,
                "text": record.text,
                "sources": record.sources,
            }
            for record in records
        ]


def save_chat_message(role, text, sources):
    with SessionLocal() as session:
        session.add(ChatRecord(role=role, text=text, sources=sources))
        session.commit()


def clear_chat_history_records():
    with SessionLocal() as session:
        session.execute(delete(ChatRecord))
        session.commit()
