"""Atomic, fail-closed activation of medically approved runtime artifacts."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Any

SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")


class GateStatus(StrEnum):
    ACTIVE = "active"
    CONFIGURATION_BLOCKED = "configuration_blocked"


class ArtifactKind(StrEnum):
    EVIDENCE_MANIFEST = "evidence_manifest"
    CLINICAL_RULES = "clinical_rules"
    GOLDEN_SCENARIOS = "golden_scenarios"


@dataclass(frozen=True)
class ArtifactRecord:
    kind: ArtifactKind
    artifact_id: str
    version: str
    path: Path
    sha256: str
    reviewer: str
    reviewed_at: date


@dataclass(frozen=True)
class GateBlocker:
    code: str
    artifact_kind: str | None = None
    detail: str | None = None


@dataclass(frozen=True)
class ArtifactGateResult:
    status: GateStatus
    active_artifacts: tuple[ArtifactRecord, ...] = ()
    blockers: tuple[GateBlocker, ...] = ()

    @property
    def blocker_codes(self) -> tuple[str, ...]:
        return tuple(blocker.code for blocker in self.blockers)


class RuntimeArtifactGate:
    """Validate a complete activation set before exposing any artifact."""

    def __init__(self, artifact_root: Path) -> None:
        self._artifact_root = artifact_root.resolve()

    def evaluate(self, activation_manifest_path: Path) -> ArtifactGateResult:
        manifest_path = activation_manifest_path.resolve()
        if not self._inside_root(manifest_path) or not manifest_path.is_file():
            return self._blocked("activation_manifest_missing")

        payload = self._load_json(manifest_path)
        if payload is None:
            return self._blocked("activation_manifest_invalid")

        blockers: list[GateBlocker] = []
        if (
            not isinstance(payload.get("activation_version"), str)
            or not payload["activation_version"].strip()
        ):
            blockers.append(GateBlocker("activation_version_invalid"))

        raw_artifacts = payload.get("artifacts")
        if not isinstance(raw_artifacts, list):
            return self._blocked("activation_manifest_invalid")

        records: list[ArtifactRecord] = []
        seen_kinds: set[ArtifactKind] = set()
        for raw_artifact in raw_artifacts:
            record, artifact_blockers = self._validate_artifact(raw_artifact)
            blockers.extend(artifact_blockers)
            if record is None:
                continue
            if record.kind in seen_kinds:
                blockers.append(GateBlocker("artifact_kind_duplicate", record.kind.value))
                continue
            seen_kinds.add(record.kind)
            records.append(record)

        missing_kinds = set(ArtifactKind) - seen_kinds
        blockers.extend(
            GateBlocker("required_artifact_missing", missing_kind.value)
            for missing_kind in sorted(missing_kinds, key=lambda item: item.value)
        )

        if blockers:
            return ArtifactGateResult(
                status=GateStatus.CONFIGURATION_BLOCKED,
                blockers=tuple(blockers),
            )

        return ArtifactGateResult(
            status=GateStatus.ACTIVE,
            active_artifacts=tuple(sorted(records, key=lambda item: item.kind.value)),
        )

    def _validate_artifact(
        self,
        raw_artifact: Any,
    ) -> tuple[ArtifactRecord | None, list[GateBlocker]]:
        if not isinstance(raw_artifact, dict):
            return None, [GateBlocker("artifact_descriptor_invalid")]

        raw_kind = raw_artifact.get("kind")
        try:
            kind = ArtifactKind(raw_kind)
        except (TypeError, ValueError):
            return None, [GateBlocker("artifact_kind_invalid")]

        blockers: list[GateBlocker] = []
        if raw_artifact.get("status") != "approved":
            blockers.append(GateBlocker("artifact_not_approved", kind.value))

        artifact_id = raw_artifact.get("artifact_id")
        version = raw_artifact.get("version")
        if not isinstance(artifact_id, str) or not artifact_id.strip():
            blockers.append(GateBlocker("artifact_identity_invalid", kind.value))
        if not isinstance(version, str) or not version.strip():
            blockers.append(GateBlocker("artifact_version_invalid", kind.value))

        approval = raw_artifact.get("approval")
        reviewer, reviewed_at = self._validate_approval(approval)
        if reviewer is None or reviewed_at is None:
            blockers.append(GateBlocker("approval_metadata_missing", kind.value))

        artifact_path = self._resolve_artifact_path(raw_artifact.get("path"))
        if artifact_path is None:
            blockers.append(GateBlocker("artifact_path_invalid", kind.value))

        expected_hash = raw_artifact.get("sha256")
        if not isinstance(expected_hash, str) or not SHA256_PATTERN.fullmatch(expected_hash):
            blockers.append(GateBlocker("artifact_hash_invalid", kind.value))
        elif artifact_path is not None:
            if not artifact_path.is_file():
                blockers.append(GateBlocker("artifact_file_missing", kind.value))
            elif hashlib.sha256(artifact_path.read_bytes()).hexdigest() != expected_hash:
                blockers.append(GateBlocker("artifact_hash_mismatch", kind.value))

        if blockers:
            return None, blockers

        assert isinstance(artifact_id, str)
        assert isinstance(version, str)
        assert isinstance(expected_hash, str)
        assert artifact_path is not None
        assert reviewer is not None
        assert reviewed_at is not None
        return (
            ArtifactRecord(
                kind=kind,
                artifact_id=artifact_id,
                version=version,
                path=artifact_path,
                sha256=expected_hash,
                reviewer=reviewer,
                reviewed_at=reviewed_at,
            ),
            [],
        )

    def _resolve_artifact_path(self, raw_path: Any) -> Path | None:
        if not isinstance(raw_path, str) or not raw_path:
            return None
        relative_path = PurePosixPath(raw_path)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            return None
        path = self._artifact_root.joinpath(*relative_path.parts).resolve()
        return path if self._inside_root(path) else None

    @staticmethod
    def _validate_approval(raw_approval: Any) -> tuple[str | None, date | None]:
        if not isinstance(raw_approval, dict):
            return None, None
        reviewer = raw_approval.get("reviewer")
        reviewed_at = raw_approval.get("reviewed_at")
        if not isinstance(reviewer, str) or not reviewer.strip():
            return None, None
        try:
            parsed_date = date.fromisoformat(reviewed_at)
        except (TypeError, ValueError):
            return None, None
        return reviewer, parsed_date

    @staticmethod
    def _load_json(path: Path) -> dict[str, Any] | None:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def _inside_root(self, path: Path) -> bool:
        return path == self._artifact_root or self._artifact_root in path.parents

    @staticmethod
    def _blocked(code: str) -> ArtifactGateResult:
        return ArtifactGateResult(
            status=GateStatus.CONFIGURATION_BLOCKED,
            blockers=(GateBlocker(code),),
        )
