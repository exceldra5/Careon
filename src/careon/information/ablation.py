"""Load reviewed Korean explanations and gate them with actual RAG matches."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from careon.artifacts.ablation import (
    AblationArtifactError,
    load_ablation_evidence_manifest,
    load_json_object,
    require_local_text_use,
    required_string,
)
from careon.rag.inspector import VectorSearchMatchView
from careon.rules.engine import RuleSet


@dataclass(frozen=True)
class AblationPatientInformation:
    """One fixed Korean explanation linked to one approved ablation locator."""

    information_id: str
    source_ref: str
    title: str
    body: str


@dataclass(frozen=True)
class AblationPatientInformationView:
    """A fixed explanation proven relevant by a concrete retrieval match."""

    information_id: str
    title: str
    body: str
    source_ref: str
    document_title: str
    locator: str


@dataclass(frozen=True)
class AblationPatientInformationCatalog:
    version: str
    review_status: str
    entries: tuple[AblationPatientInformation, ...]

    def require(self, source_ref: str) -> AblationPatientInformation:
        for entry in self.entries:
            if entry.source_ref == source_ref:
                return entry
        raise AblationArtifactError(
            f"patient information is missing for source reference: {source_ref}"
        )

    def select(
        self,
        matches: tuple[VectorSearchMatchView, ...],
        *,
        allowed_source_refs: tuple[str, ...],
        max_items: int = 3,
    ) -> tuple[AblationPatientInformationView, ...]:
        if max_items < 1:
            raise ValueError("max_items must be positive")
        if self.review_status != "approved":
            return ()
        allowed = set(allowed_source_refs)
        entries_by_ref = {entry.source_ref: entry for entry in self.entries}
        selected: list[AblationPatientInformationView] = []
        seen: set[str] = set()
        seen_titles: set[str] = set()
        for match in matches:
            if match.review_status != "approved":
                continue
            if match.locator not in allowed or match.locator in seen:
                continue
            entry = entries_by_ref.get(match.locator)
            if entry is None:
                continue
            if entry.title in seen_titles:
                continue
            selected.append(
                AblationPatientInformationView(
                    information_id=entry.information_id,
                    title=entry.title,
                    body=entry.body,
                    source_ref=entry.source_ref,
                    document_title=match.document_title,
                    locator=match.locator,
                )
            )
            seen.add(match.locator)
            seen_titles.add(entry.title)
            if len(selected) == max_items:
                break
        return tuple(selected)


class AblationPatientInformationCatalogLoader:
    """Validate explanation locators against local-use evidence and reviewed rules."""

    def load(
        self,
        catalog_path: Path,
        ruleset: RuleSet,
        manifest_path: Path,
    ) -> AblationPatientInformationCatalog:
        if not ruleset.version.endswith("-ablation"):
            raise AblationArtifactError("patient information catalog requires an ablation ruleset")
        manifest = load_ablation_evidence_manifest(manifest_path)
        payload = load_json_object(catalog_path)
        version = required_string(payload, "patient_information_catalog_version")
        if not version.endswith("-ablation"):
            raise AblationArtifactError(
                "patient information catalog version must be marked ablation"
            )
        review = payload.get("review")
        if not isinstance(review, dict) or review.get("status") not in {
            "draft",
            "approved",
        }:
            raise AblationArtifactError(
                "ablation patient information review status must be draft or approved"
            )

        local_source_refs: set[str] = set()
        for document in manifest.documents:
            try:
                require_local_text_use(document)
            except AblationArtifactError:
                continue
            local_source_refs.update(document.location_ids)
        rule_source_refs = {source_ref for rule in ruleset.rules for source_ref in rule.source_refs}
        allowed_source_refs = local_source_refs & rule_source_refs

        raw_entries = payload.get("entries")
        if not isinstance(raw_entries, list) or not raw_entries:
            raise AblationArtifactError("ablation patient information catalog requires entries")
        entries = tuple(self._parse_entry(item, allowed_source_refs) for item in raw_entries)
        information_ids = tuple(entry.information_id for entry in entries)
        source_refs = tuple(entry.source_ref for entry in entries)
        if len(set(information_ids)) != len(information_ids):
            raise AblationArtifactError("patient information IDs must be unique")
        if len(set(source_refs)) != len(source_refs):
            raise AblationArtifactError("patient information source references must be unique")
        return AblationPatientInformationCatalog(
            version=version,
            review_status=str(review["status"]),
            entries=entries,
        )

    @staticmethod
    def _parse_entry(
        payload: Any,
        allowed_source_refs: set[str],
    ) -> AblationPatientInformation:
        if not isinstance(payload, dict):
            raise AblationArtifactError("patient information entry must be an object")
        source_ref = required_string(payload, "source_ref")
        if source_ref not in allowed_source_refs:
            raise AblationArtifactError(
                "patient information source reference is not linked to a reviewed rule"
            )
        return AblationPatientInformation(
            information_id=required_string(payload, "information_id"),
            source_ref=source_ref,
            title=required_string(payload, "title"),
            body=required_string(payload, "body"),
        )


__all__ = [
    "AblationPatientInformation",
    "AblationPatientInformationCatalog",
    "AblationPatientInformationCatalogLoader",
    "AblationPatientInformationView",
]
