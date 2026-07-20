"""SQLite persistence for synthetic sessions and immutable message records."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, String, Text, create_engine, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from careon.api.ablation_contracts import AblationMessageRequest, AblationMessageResponse
from careon.api.contracts import (
    MessageRequest,
    MessageResponse,
    SessionCreatedResponse,
    SessionCreateRequest,
    SyntheticPatientProfile,
)


class Base(DeclarativeBase):
    pass


class SessionRow(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    profile_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class MessageRow(Base):
    __tablename__ = "session_messages"

    message_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    trace_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    request_json: Mapped[str] = mapped_column(Text, nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


class AblationMessageRow(Base):
    __tablename__ = "ablation_session_messages"

    message_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    session_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    trace_id: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    request_json: Mapped[str] = mapped_column(Text, nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)


@dataclass(frozen=True)
class StoredMessage:
    message_id: UUID
    session_id: UUID
    trace_id: UUID
    request: MessageRequest
    response: MessageResponse
    created_at: datetime


@dataclass(frozen=True)
class StoredSession:
    session_id: UUID
    synthetic: bool
    profile: SyntheticPatientProfile
    created_at: datetime


@dataclass(frozen=True)
class StoredAblationMessage:
    message_id: UUID
    session_id: UUID
    trace_id: UUID
    request: AblationMessageRequest
    response: AblationMessageResponse
    created_at: datetime


class SessionStorage:
    def __init__(self, database_url: str) -> None:
        if not database_url.startswith("sqlite:///"):
            raise ValueError("SessionStorage supports only sqlite:/// URLs")
        self._engine: Engine = create_engine(database_url)

    def initialize(self) -> None:
        Base.metadata.create_all(self._engine)

    def create_session(self, request: SessionCreateRequest) -> SessionCreatedResponse:
        session_id = uuid4()
        created_at = datetime.now(UTC)
        row = SessionRow(
            session_id=str(session_id),
            synthetic=request.synthetic,
            profile_json=request.model_dump_json(),
            created_at=created_at.isoformat(),
        )
        with Session(self._engine) as session:
            session.add(row)
            session.commit()
        return SessionCreatedResponse(
            session_id=session_id,
            synthetic=True,
            created_at=created_at,
        )

    def session_exists(self, session_id: UUID) -> bool:
        with Session(self._engine) as session:
            return session.get(SessionRow, str(session_id)) is not None

    def read_session(self, session_id: UUID) -> StoredSession | None:
        with Session(self._engine) as session:
            row = session.get(SessionRow, str(session_id))
        if row is None:
            return None
        request = SessionCreateRequest.model_validate_json(row.profile_json)
        return StoredSession(
            session_id=UUID(row.session_id),
            synthetic=row.synthetic,
            profile=request.profile,
            created_at=datetime.fromisoformat(row.created_at),
        )

    def append_message(
        self,
        session_id: UUID,
        request: MessageRequest,
        response: MessageResponse,
    ) -> StoredMessage:
        message_id = uuid4()
        created_at = datetime.now(UTC)
        row = MessageRow(
            message_id=str(message_id),
            session_id=str(session_id),
            trace_id=str(response.trace_id),
            request_json=request.model_dump_json(),
            response_json=response.model_dump_json(),
            created_at=created_at.isoformat(),
        )
        with Session(self._engine) as session:
            session.add(row)
            session.commit()
        return StoredMessage(
            message_id=message_id,
            session_id=session_id,
            trace_id=response.trace_id,
            request=request,
            response=response,
            created_at=created_at,
        )

    def read_messages(self, session_id: UUID) -> tuple[StoredMessage, ...]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(MessageRow)
                .where(MessageRow.session_id == str(session_id))
                .order_by(MessageRow.created_at, MessageRow.message_id)
            ).all()
        return tuple(self._from_row(row) for row in rows)

    def append_ablation_message(
        self,
        session_id: UUID,
        request: AblationMessageRequest,
        response: AblationMessageResponse,
    ) -> StoredAblationMessage:
        message_id = uuid4()
        created_at = datetime.now(UTC)
        row = AblationMessageRow(
            message_id=str(message_id),
            session_id=str(session_id),
            trace_id=str(response.trace_id),
            request_json=request.model_dump_json(),
            response_json=response.model_dump_json(),
            created_at=created_at.isoformat(),
        )
        with Session(self._engine) as session:
            session.add(row)
            session.commit()
        return StoredAblationMessage(
            message_id=message_id,
            session_id=session_id,
            trace_id=response.trace_id,
            request=request,
            response=response,
            created_at=created_at,
        )

    def read_ablation_messages(
        self,
        session_id: UUID,
    ) -> tuple[StoredAblationMessage, ...]:
        with Session(self._engine) as session:
            rows = session.scalars(
                select(AblationMessageRow)
                .where(AblationMessageRow.session_id == str(session_id))
                .order_by(AblationMessageRow.created_at, AblationMessageRow.message_id)
            ).all()
        return tuple(self._ablation_from_row(row) for row in rows)

    def close(self) -> None:
        self._engine.dispose()

    @staticmethod
    def _from_row(row: MessageRow) -> StoredMessage:
        return StoredMessage(
            message_id=UUID(row.message_id),
            session_id=UUID(row.session_id),
            trace_id=UUID(row.trace_id),
            request=MessageRequest.model_validate_json(row.request_json),
            response=MessageResponse.model_validate_json(row.response_json),
            created_at=datetime.fromisoformat(row.created_at),
        )

    @staticmethod
    def _ablation_from_row(row: AblationMessageRow) -> StoredAblationMessage:
        return StoredAblationMessage(
            message_id=UUID(row.message_id),
            session_id=UUID(row.session_id),
            trace_id=UUID(row.trace_id),
            request=AblationMessageRequest.model_validate_json(row.request_json),
            response=AblationMessageResponse.model_validate_json(row.response_json),
            created_at=datetime.fromisoformat(row.created_at),
        )
