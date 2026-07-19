"""Strict parsing for reviewerless, non-production ablation artifacts."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SHA256_PATTERN = re.compile(r"^[a-f0-9]{64}$")
LOCAL_TEXT_PERMISSIONS = frozenset({"local_only", "repository_allowed"})


class AblationArtifactError(ValueError):
    """Raised when an artifact is unsafe or ambiguous for an ablation run."""


@dataclass(frozen=True)
class AblationSourceLocation:
    location_id: str
    locator: str


@dataclass(frozen=True)
class AblationEvidenceDocument:
    document_id: str
    version: str
    title: str
    sha256: str
    status: str
    storage_permission: str
    source_locations: tuple[AblationSourceLocation, ...]

    @property
    def location_ids(self) -> frozenset[str]:
        return frozenset(location.location_id for location in self.source_locations)


@dataclass(frozen=True)
class AblationEvidenceManifest:
    version: str
    documents: tuple[AblationEvidenceDocument, ...]

    @property
    def documents_by_id(self) -> dict[str, AblationEvidenceDocument]:
        return {document.document_id: document for document in self.documents}


def load_ablation_evidence_manifest(path: Path) -> AblationEvidenceManifest:
    payload = _load_object(path)
    version = _required_string(payload, "manifest_version")
    if not version.endswith("-ablation"):
        raise AblationArtifactError("manifest version must be explicitly marked ablation")

    review = payload.get("review")
    if not isinstance(review, dict) or review.get("status") != "approved":
        raise AblationArtifactError("ablation manifest review status must be approved")

    raw_documents = payload.get("documents")
    if not isinstance(raw_documents, list) or not raw_documents:
        raise AblationArtifactError("ablation manifest requires documents")

    documents: list[AblationEvidenceDocument] = []
    seen_document_ids: set[str] = set()
    seen_location_ids: set[str] = set()
    for raw_document in raw_documents:
        if not isinstance(raw_document, dict):
            raise AblationArtifactError("manifest document must be an object")
        document_id = _required_string(raw_document, "document_id")
        if document_id in seen_document_ids:
            raise AblationArtifactError(f"duplicate document id: {document_id}")
        seen_document_ids.add(document_id)

        sha256 = _required_string(raw_document, "sha256")
        if not SHA256_PATTERN.fullmatch(sha256):
            raise AblationArtifactError(f"invalid document hash: {document_id}")

        raw_locations = raw_document.get("source_locations")
        if not isinstance(raw_locations, list) or not raw_locations:
            raise AblationArtifactError(f"document requires source locations: {document_id}")
        locations: list[AblationSourceLocation] = []
        for raw_location in raw_locations:
            if not isinstance(raw_location, dict):
                raise AblationArtifactError("source location must be an object")
            location_id = _required_string(raw_location, "location_id")
            if location_id in seen_location_ids:
                raise AblationArtifactError(f"duplicate source location: {location_id}")
            if not location_id.startswith(f"{document_id}#"):
                raise AblationArtifactError(f"source location has wrong document id: {location_id}")
            seen_location_ids.add(location_id)
            locations.append(
                AblationSourceLocation(
                    location_id=location_id,
                    locator=_required_string(raw_location, "locator"),
                )
            )

        documents.append(
            AblationEvidenceDocument(
                document_id=document_id,
                version=_required_string(raw_document, "version"),
                title=_required_string(raw_document, "title"),
                sha256=sha256,
                status=_required_string(raw_document, "status"),
                storage_permission=_required_string(raw_document, "storage_permission"),
                source_locations=tuple(locations),
            )
        )

    return AblationEvidenceManifest(version=version, documents=tuple(documents))


def require_local_text_use(document: AblationEvidenceDocument) -> None:
    if document.status != "approved":
        raise AblationArtifactError(
            f"document is not approved for ablation: {document.document_id}"
        )
    if document.storage_permission not in LOCAL_TEXT_PERMISSIONS:
        raise AblationArtifactError(
            f"document does not permit local text use: {document.document_id}"
        )


def load_json_object(path: Path) -> dict[str, Any]:
    return _load_object(path)


def required_string(payload: dict[str, Any], field: str) -> str:
    return _required_string(payload, field)


def _load_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise AblationArtifactError(f"artifact could not be loaded: {path}") from error
    if not isinstance(payload, dict):
        raise AblationArtifactError("artifact root must be an object")
    return payload


def _required_string(payload: dict[str, Any], field: str) -> str:
    value = payload.get(field)
    if not isinstance(value, str) or not value.strip():
        raise AblationArtifactError(f"artifact field must be a non-empty string: {field}")
    return value.strip()
