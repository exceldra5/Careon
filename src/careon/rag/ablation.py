"""Local-only corpus loading for CareON ablation experiments."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from careon.artifacts.ablation import (
    AblationArtifactError,
    load_ablation_evidence_manifest,
    load_json_object,
    require_local_text_use,
    required_string,
)
from careon.rag.pipeline import (
    ChunkBuilder,
    EvidenceChunk,
    EvidenceDocument,
    EvidenceStatus,
    SourceSection,
)


@dataclass(frozen=True)
class AblationCorpus:
    corpus_version: str
    manifest_version: str
    chunks: tuple[EvidenceChunk, ...]


class AblationCorpusLoader:
    """Build traceable chunks without granting product-runtime activation."""

    def load(self, manifest_path: Path, sections_path: Path) -> AblationCorpus:
        manifest = load_ablation_evidence_manifest(manifest_path)
        payload = load_json_object(sections_path)
        corpus_version = required_string(payload, "corpus_version")
        if not corpus_version.endswith("-ablation"):
            raise AblationArtifactError("corpus version must be explicitly marked ablation")
        manifest_version = required_string(payload, "manifest_version")
        if manifest_version != manifest.version:
            raise AblationArtifactError("corpus manifest version does not match evidence manifest")

        raw_sections = payload.get("sections")
        if not isinstance(raw_sections, list) or not raw_sections:
            raise AblationArtifactError("ablation corpus requires source sections")

        documents = manifest.documents_by_id
        sections_by_document: dict[str, list[SourceSection]] = {}
        for raw_section in raw_sections:
            if not isinstance(raw_section, dict):
                raise AblationArtifactError("corpus section must be an object")
            document_id = required_string(raw_section, "document_id")
            location_id = required_string(raw_section, "location_id")
            text = required_string(raw_section, "text")
            clinical_domain = raw_section.get("clinical_domain", "unclassified")
            review_status = raw_section.get("review_status", "approved")
            raw_rule_ids = raw_section.get("applicable_rule_ids", [])
            if not isinstance(clinical_domain, str) or not clinical_domain.strip():
                raise AblationArtifactError("corpus clinical domain must be a string")
            if review_status not in {"approved", "evidence_only"}:
                raise AblationArtifactError("corpus review status is invalid")
            if (
                not isinstance(raw_rule_ids, list)
                or not all(isinstance(item, str) and item.strip() for item in raw_rule_ids)
                or len(set(raw_rule_ids)) != len(raw_rule_ids)
            ):
                raise AblationArtifactError("corpus applicable rule IDs are invalid")
            document = documents.get(document_id)
            if document is None:
                raise AblationArtifactError(f"corpus document is not in manifest: {document_id}")
            require_local_text_use(document)
            if location_id not in document.location_ids:
                raise AblationArtifactError(f"unknown source location: {location_id}")
            sections_by_document.setdefault(document_id, []).append(
                SourceSection(
                    locator=location_id,
                    text=text,
                    clinical_domain=clinical_domain.strip(),
                    applicable_rule_ids=tuple(raw_rule_ids),
                    review_status=review_status,
                )
            )

        chunks: list[EvidenceChunk] = []
        builder = ChunkBuilder()
        for document_id in sorted(sections_by_document):
            document = documents[document_id]
            evidence_document = EvidenceDocument(
                document_id=document.document_id,
                version=document.version,
                title=document.title,
                sha256=document.sha256,
                status=EvidenceStatus.APPROVED,
            )
            sections = tuple(sections_by_document[document_id])
            chunks.extend(builder.build(evidence_document, sections))

        return AblationCorpus(
            corpus_version=corpus_version,
            manifest_version=manifest.version,
            chunks=tuple(chunks),
        )


__all__ = ["AblationArtifactError", "AblationCorpus", "AblationCorpusLoader"]
