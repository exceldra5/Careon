from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.exc import DatabaseError

from careon.api.contracts import AuditEventContract
from careon.audit.storage import AuditStorage


def _event(
    trace_id: UUID,
    *,
    event_id: UUID | None = None,
    event_type: str = "fixture.recorded",
    payload: dict | None = None,
    versions: dict[str, str] | None = None,
) -> AuditEventContract:
    return AuditEventContract(
        event_id=event_id or uuid4(),
        trace_id=trace_id,
        event_type=event_type,
        occurred_at=datetime(2000, 1, 1, tzinfo=UTC),
        payload=payload or {"fixture": "value"},
        versions=versions or {"runtime": "fixture-v1"},
    )


class AuditStorageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "audit.db"
        self.storage = AuditStorage(f"sqlite:///{database_path}")
        self.storage.initialize()

    def tearDown(self) -> None:
        self.storage.close()
        self.temporary_directory.cleanup()

    def test_append_and_read_trace_preserves_contract(self) -> None:
        trace_id = uuid4()
        session_id = uuid4()
        event = _event(trace_id)

        stored = self.storage.append(session_id, event)
        events = self.storage.read_trace(trace_id)

        self.assertEqual(event.event_id, stored.event.event_id)
        self.assertEqual(session_id, stored.session_id)
        self.assertEqual((stored,), events)

    def test_events_form_a_verifiable_hash_chain_per_trace(self) -> None:
        trace_id = uuid4()
        session_id = uuid4()

        first = self.storage.append(session_id, _event(trace_id, event_type="fixture.first"))
        second = self.storage.append(session_id, _event(trace_id, event_type="fixture.second"))

        self.assertIsNone(first.previous_event_hash)
        self.assertEqual(first.event_hash, second.previous_event_hash)
        self.assertNotEqual(first.event_hash, second.event_hash)
        self.assertTrue(self.storage.verify_trace(trace_id))

    def test_database_rejects_update_and_delete(self) -> None:
        trace_id = uuid4()
        stored = self.storage.append(uuid4(), _event(trace_id))

        with self.assertRaises(DatabaseError), self.storage.engine.begin() as connection:
            connection.execute(
                text("UPDATE audit_events SET event_type = :value WHERE event_id = :event_id"),
                {"value": "fixture.changed", "event_id": str(stored.event.event_id)},
            )
        with self.assertRaises(DatabaseError), self.storage.engine.begin() as connection:
            connection.execute(
                text("DELETE FROM audit_events WHERE event_id = :event_id"),
                {"event_id": str(stored.event.event_id)},
            )

    def test_sensitive_payload_key_is_rejected(self) -> None:
        event = _event(uuid4(), payload={"nested": {"api_key": "synthetic-value"}})

        with self.assertRaisesRegex(ValueError, "sensitive"):
            self.storage.append(uuid4(), event)

    def test_empty_versions_are_rejected(self) -> None:
        event = _event(uuid4())
        event = event.model_copy(update={"versions": {}})

        with self.assertRaisesRegex(ValueError, "versions"):
            self.storage.append(uuid4(), event)

    def test_duplicate_event_id_is_rejected(self) -> None:
        event_id = uuid4()
        trace_id = uuid4()
        session_id = uuid4()
        self.storage.append(session_id, _event(trace_id, event_id=event_id))

        with self.assertRaisesRegex(ValueError, "event_id"):
            self.storage.append(session_id, _event(trace_id, event_id=event_id))

    def test_read_trace_does_not_mix_other_traces(self) -> None:
        first_trace = uuid4()
        second_trace = uuid4()
        session_id = uuid4()
        first = self.storage.append(session_id, _event(first_trace))
        self.storage.append(session_id, _event(second_trace))

        self.assertEqual((first,), self.storage.read_trace(first_trace))


if __name__ == "__main__":
    unittest.main()
