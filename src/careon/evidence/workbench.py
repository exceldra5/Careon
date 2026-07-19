"""Prepare reviewable evidence candidates without granting approval or activation."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from pathlib import Path
from urllib.parse import urlparse

IDENTIFIER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]+$")
VERSION_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]+$")
TEXT_SUFFIXES = {".md", ".txt"}


class StoragePermission(StrEnum):
    METADATA_ONLY = "metadata_only"
    REPOSITORY_ALLOWED = "repository_allowed"


class ExtractionStatus(StrEnum):
    NOT_PERMITTED = "not_permitted"
    EXTRACTED = "extracted"
    MANUAL_REQUIRED = "manual_required"


@dataclass(frozen=True)
class EvidenceRegistration:
    document_id: str
    title: str
    publisher: str
    version: str
    published_at: date
    source_url: str
    storage_permission: StoragePermission
    registered_by: str


@dataclass(frozen=True)
class RegistrationResult:
    manifest_path: Path
    review_path: Path
    extraction_status: ExtractionStatus
    raw_path: Path | None = None
    extracted_path: Path | None = None
    chunks_path: Path | None = None


class EvidenceWorkbench:
    """Create draft/candidate artifacts only; medical approval remains external."""

    def __init__(self, data_root: Path) -> None:
        self._data_root = data_root

    def register(
        self,
        source_path: Path,
        registration: EvidenceRegistration,
    ) -> RegistrationResult:
        source_path = source_path.resolve()
        self._validate(source_path, registration)

        candidate_name = f"{registration.document_id}__{registration.version}"
        manifest_path = (
            self._data_root / "evidence" / "manifest" / "candidates" / f"{candidate_name}.json"
        )
        if manifest_path.exists():
            raise FileExistsError(f"candidate already exists: {manifest_path.name}")

        checksum = hashlib.sha256(source_path.read_bytes()).hexdigest()
        registered_at = datetime.now(UTC).date().isoformat()
        manifest = {
            "manifest_version": f"candidate-{candidate_name}",
            "review": {"status": "draft", "reviewer": None, "reviewed_at": None},
            "documents": [
                {
                    "document_id": registration.document_id,
                    "title": registration.title,
                    "publisher": registration.publisher,
                    "version": registration.version,
                    "published_at": registration.published_at.isoformat(),
                    "source_url": registration.source_url,
                    "original_filename": source_path.name,
                    "sha256": checksum,
                    "status": "draft",
                    "storage_permission": registration.storage_permission.value,
                    "registered_by": registration.registered_by,
                    "registered_at": registered_at,
                    "source_locations": [
                        {
                            "location_id": "PENDING_REVIEW",
                            "locator": "pending-medical-review",
                            "clinical_scope": "pending-medical-review",
                        }
                    ],
                }
            ],
        }
        self._write_json(manifest_path, manifest)

        raw_path: Path | None = None
        extracted_path: Path | None = None
        chunks_path: Path | None = None
        extraction_status = ExtractionStatus.NOT_PERMITTED
        paragraph_count = 0

        if registration.storage_permission == StoragePermission.REPOSITORY_ALLOWED:
            raw_path = (
                self._data_root
                / "evidence"
                / "raw"
                / "candidates"
                / registration.document_id
                / source_path.name
            )
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, raw_path)
            paragraphs = self._extract_paragraphs(source_path)
            if paragraphs is None:
                extraction_status = ExtractionStatus.MANUAL_REQUIRED
            else:
                extraction_status = ExtractionStatus.EXTRACTED
                paragraph_count = len(paragraphs)
                extracted_path = (
                    self._data_root
                    / "evidence"
                    / "extracted"
                    / "candidates"
                    / f"{candidate_name}.jsonl"
                )
                chunks_path = (
                    self._data_root
                    / "evidence"
                    / "chunks"
                    / "candidates"
                    / f"{candidate_name}.jsonl"
                )
                records = self._paragraph_records(registration, checksum, paragraphs)
                self._write_jsonl(extracted_path, records)
                self._write_jsonl(chunks_path, records)

        review_path = (
            self._data_root / "retrieval-preview" / "candidates" / f"{candidate_name}_review.md"
        )
        review_path.parent.mkdir(parents=True, exist_ok=True)
        review_path.write_text(
            self._review_markdown(
                registration,
                checksum,
                extraction_status,
                paragraph_count,
            ),
            encoding="utf-8",
        )

        return RegistrationResult(
            manifest_path=manifest_path,
            review_path=review_path,
            extraction_status=extraction_status,
            raw_path=raw_path,
            extracted_path=extracted_path,
            chunks_path=chunks_path,
        )

    @staticmethod
    def _validate(source_path: Path, registration: EvidenceRegistration) -> None:
        if not source_path.is_file():
            raise FileNotFoundError(f"source file does not exist: {source_path.name}")
        if not IDENTIFIER_PATTERN.fullmatch(registration.document_id):
            raise ValueError(
                "document_id must use uppercase letters, digits, dot, dash, or underscore"
            )
        if not VERSION_PATTERN.fullmatch(registration.version):
            raise ValueError("version contains unsupported characters")
        for field_name in ("title", "publisher", "registered_by"):
            if not getattr(registration, field_name).strip():
                raise ValueError(f"{field_name} must not be blank")
        source_url = urlparse(registration.source_url)
        if source_url.scheme not in {"http", "https"} or not source_url.netloc:
            raise ValueError("source_url must be an absolute HTTP(S) URL")

    @staticmethod
    def _extract_paragraphs(source_path: Path) -> tuple[str, ...] | None:
        if source_path.suffix.lower() not in TEXT_SUFFIXES:
            return None
        try:
            text = source_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            return None
        if "\x00" in text:
            return None
        paragraphs = tuple(
            paragraph.strip() for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()
        )
        return paragraphs or None

    @staticmethod
    def _paragraph_records(
        registration: EvidenceRegistration,
        document_hash: str,
        paragraphs: tuple[str, ...],
    ) -> tuple[dict[str, str], ...]:
        records = []
        for index, paragraph in enumerate(paragraphs, start=1):
            locator = f"paragraph-{index:04d}"
            content_hash = hashlib.sha256(paragraph.encode("utf-8")).hexdigest()
            identity = "|".join(
                (registration.document_id, registration.version, locator, content_hash)
            )
            records.append(
                {
                    "chunk_id": f"CHUNK_{hashlib.sha256(identity.encode()).hexdigest()[:24]}",
                    "document_id": registration.document_id,
                    "document_version": registration.version,
                    "document_hash": document_hash,
                    "locator": locator,
                    "text": paragraph,
                    "content_hash": content_hash,
                    "status": "candidate",
                }
            )
        return tuple(records)

    @staticmethod
    def _write_json(path: Path, value: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(value, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def _write_jsonl(path: Path, records: tuple[dict[str, str], ...]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
            encoding="utf-8",
        )

    @staticmethod
    def _review_markdown(
        registration: EvidenceRegistration,
        checksum: str,
        extraction_status: ExtractionStatus,
        paragraph_count: int,
    ) -> str:
        return f"""# Evidence Candidate Review: {registration.document_id}

- Status: `draft`
- Vector index: `candidate`
- Version: `{registration.version}`
- Source URL: {registration.source_url}
- Storage permission: `{registration.storage_permission.value}`
- SHA-256: `{checksum}`
- Extraction status: `{extraction_status.value}`
- Extracted paragraph count: `{paragraph_count}`

## Medical Review Checklist

- [ ] 원문 제목, 발행기관, 판본과 URL을 확인했습니다.
- [ ] public 재배포 권한과 파생 데이터 공유 범위를 확인했습니다.
- [ ] 각 locator와 추출 텍스트를 원문과 대조했습니다.
- [ ] 적용 범위와 제외 범위를 의료 담당자가 기록했습니다.
- [ ] 별도 approval record에 승인, 수정 또는 차단 결정을 남겼습니다.

이 파일은 검토 후보를 정리할 뿐 승인 또는 active 전환을 수행하지 않습니다.
"""
