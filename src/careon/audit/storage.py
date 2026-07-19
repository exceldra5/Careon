"""SQLite-backed append-only audit trail with per-trace hash chaining."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import String, Text, create_engine, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from careon.api.contracts import AuditEventContract

SENSITIVE_KEYS = {"api_key", "authorization", "password", "secret", "token"}


class Base(DeclarativeBase):
    pass


class AuditEventRow(Base):
    __tablename__ = "audit_events"

    sequence: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    trace_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    session_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    occurred_at: Mapped[str] = mapped_column(String(40), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    versions_json: Mapped[str] = mapped_column(Text, nullable=False)
    previous_event_hash: Mapped[str | None] = mapped_column(String(64))
    event_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)


@dataclass(frozen=True)
class StoredAuditEvent:
    session_id: UUID
    event: AuditEventContract
    previous_event_hash: str | None
    event_hash: str


class AuditStorage:
    def __init__(self, database_url: str) -> None:
        if not database_url.startswith("sqlite:///"):
            raise ValueError("AuditStorage supports only sqlite:/// URLs")
        self._engine = create_engine(database_url)

    @property
    def engine(self) -> Engine:
        return self._engine

    def initialize(self) -> None:
        Base.metadata.create_all(self._engine)
        with self._engine.begin() as connection:
            connection.execute(
                text(
                    """
                    CREATE TRIGGER IF NOT EXISTS audit_events_no_update
                    BEFORE UPDATE ON audit_events
                    BEGIN
                        SELECT RAISE(ABORT, 'audit_events is append-only');
                    END
                    """
                )
            )
            connection.execute(
                text(
                    """
                    CREATE TRIGGER IF NOT EXISTS audit_events_no_delete
                    BEFORE DELETE ON audit_events
                    BEGIN
                        SELECT RAISE(ABORT, 'audit_events is append-only');
                    END
                    """
                )
            )

    def append(self, session_id: UUID, event: AuditEventContract) -> StoredAuditEvent:
        self._validate_event(event)
        with Session(self._engine) as session:
            previous_hash = session.scalar(
                select(AuditEventRow.event_hash)
                .where(AuditEventRow.trace_id == str(event.trace_id))
                .order_by(AuditEventRow.sequence.desc())
                .limit(1)
            )
            event_hash = self._event_hash(session_id, event, previous_hash)
            row = AuditEventRow(
                event_id=str(event.event_id),
                trace_id=str(event.trace_id),
                session_id=str(session_id),
                event_type=event.event_type,
                occurred_at=event.occurred_at.isoformat(),
                payload_json=self._canonical_json(event.payload),
                versions_json=self._canonical_json(event.versions),
                previous_event_hash=previous_hash,
                event_hash=event_hash,
            )
            session.add(row)
            try:
                session.commit()
            except IntegrityError as error:
                session.rollback()
                raise ValueError("event_id must be unique") from error

        return StoredAuditEvent(
            session_id=session_id,
            event=event,
            previous_event_hash=previous_hash,
            event_hash=event_hash,
        )

    def read_trace(self, trace_id: UUID) -> tuple[StoredAuditEvent, ...]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(AuditEventRow)
                .where(AuditEventRow.trace_id == str(trace_id))
                .order_by(AuditEventRow.sequence)
            ).all()
        return tuple(self._from_row(row) for row in rows)

    def read_session(self, session_id: UUID) -> tuple[StoredAuditEvent, ...]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(AuditEventRow)
                .where(AuditEventRow.session_id == str(session_id))
                .order_by(AuditEventRow.sequence)
            ).all()
        return tuple(self._from_row(row) for row in rows)

    def verify_trace(self, trace_id: UUID) -> bool:
        previous_hash: str | None = None
        for stored in self.read_trace(trace_id):
            if stored.previous_event_hash != previous_hash:
                return False
            expected_hash = self._event_hash(stored.session_id, stored.event, previous_hash)
            if stored.event_hash != expected_hash:
                return False
            previous_hash = stored.event_hash
        return True

    def close(self) -> None:
        self._engine.dispose()

    @classmethod
    def _event_hash(
        cls,
        session_id: UUID,
        event: AuditEventContract,
        previous_hash: str | None,
    ) -> str:
        hash_payload = {
            "event": event.model_dump(mode="json"),
            "previous_event_hash": previous_hash,
            "session_id": str(session_id),
        }
        return hashlib.sha256(cls._canonical_json(hash_payload).encode("utf-8")).hexdigest()

    @staticmethod
    def _canonical_json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)

    @classmethod
    def _validate_event(cls, event: AuditEventContract) -> None:
        if not event.versions or any(not key or not value for key, value in event.versions.items()):
            raise ValueError("audit event versions must contain non-empty values")
        if cls._contains_sensitive_key(event.payload):
            raise ValueError("audit payload contains a sensitive key")

    @classmethod
    def _contains_sensitive_key(cls, value: Any) -> bool:
        if isinstance(value, dict):
            for key, nested_value in value.items():
                normalized_key = str(key).strip().lower().replace("-", "_")
                if normalized_key in SENSITIVE_KEYS or normalized_key.endswith("_token"):
                    return True
                if cls._contains_sensitive_key(nested_value):
                    return True
        elif isinstance(value, list):
            return any(cls._contains_sensitive_key(item) for item in value)
        return False

    @staticmethod
    def _from_row(row: AuditEventRow) -> StoredAuditEvent:
        event = AuditEventContract(
            event_id=UUID(row.event_id),
            trace_id=UUID(row.trace_id),
            event_type=row.event_type,
            occurred_at=row.occurred_at,
            payload=json.loads(row.payload_json),
            versions=json.loads(row.versions_json),
        )
        return StoredAuditEvent(
            session_id=UUID(row.session_id),
            event=event,
            previous_event_hash=row.previous_event_hash,
            event_hash=row.event_hash,
        )
