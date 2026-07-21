"""Load fixed action guidance restricted to reviewed ablation rule outputs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from careon.api.contracts import DecisionStatus
from careon.artifacts.ablation import (
    AblationArtifactError,
    load_ablation_evidence_manifest,
    load_json_object,
    require_local_text_use,
    required_string,
)
from careon.rules.engine import RuleSet

ActionUrgency = Literal["immediate", "prompt", "routine"]
_ACTION_STATUSES = {
    DecisionStatus.URGENT_EVALUATION,
    DecisionStatus.CONTACT_CLINICIAN,
    DecisionStatus.SELF_CARE,
}


@dataclass(frozen=True)
class AblationAction:
    """A fixed user-facing action backed by explicit rule source references."""

    message_id: str
    status: DecisionStatus
    urgency: ActionUrgency
    title: str
    steps: tuple[str, ...]
    source_refs: tuple[str, ...]


@dataclass(frozen=True)
class AblationActionCatalog:
    version: str
    actions: tuple[AblationAction, ...]

    def require(self, message_id: str) -> AblationAction:
        for action in self.actions:
            if action.message_id == message_id:
                return action
        raise AblationArtifactError(f"fixed action is missing: {message_id}")


class AblationActionCatalogLoader:
    """Validate fixed guidance against both the ruleset and evidence manifest."""

    def load(
        self,
        catalog_path: Path,
        ruleset: RuleSet,
        manifest_path: Path,
    ) -> AblationActionCatalog:
        if not ruleset.version.endswith("-ablation"):
            raise AblationArtifactError("action catalog requires an ablation ruleset")
        manifest = load_ablation_evidence_manifest(manifest_path)
        payload = load_json_object(catalog_path)
        version = required_string(payload, "action_catalog_version")
        if not version.endswith("-ablation"):
            raise AblationArtifactError("action catalog version must be marked ablation")
        review = payload.get("review")
        if not isinstance(review, dict) or review.get("status") != "approved":
            raise AblationArtifactError("ablation action catalog review status must be approved")

        allowed_source_refs: set[str] = set()
        for document in manifest.documents:
            try:
                require_local_text_use(document)
            except AblationArtifactError:
                continue
            allowed_source_refs.update(document.location_ids)

        linked_rules: dict[str, list[Any]] = {}
        for rule in ruleset.rules:
            linked_rules.setdefault(rule.fixed_message_id, []).append(rule)

        raw_actions = payload.get("actions")
        if not isinstance(raw_actions, list) or not raw_actions:
            raise AblationArtifactError("ablation action catalog requires actions")
        actions = tuple(
            self._parse_action(item, linked_rules, allowed_source_refs) for item in raw_actions
        )
        message_ids = tuple(action.message_id for action in actions)
        if len(set(message_ids)) != len(message_ids):
            raise AblationArtifactError("fixed action message ids must be unique")

        missing = sorted(set(linked_rules) - set(message_ids))
        if missing:
            raise AblationArtifactError(f"fixed action is missing: {missing[0]}")
        unknown = sorted(set(message_ids) - set(linked_rules))
        if unknown:
            raise AblationArtifactError(f"fixed action has no linked rule: {unknown[0]}")
        return AblationActionCatalog(version=version, actions=actions)

    def _parse_action(
        self,
        payload: Any,
        linked_rules: dict[str, list[Any]],
        allowed_source_refs: set[str],
    ) -> AblationAction:
        if not isinstance(payload, dict):
            raise AblationArtifactError("fixed action must be an object")
        message_id = required_string(payload, "message_id")
        rules = linked_rules.get(message_id)
        if not rules:
            raise AblationArtifactError(f"fixed action has no linked rule: {message_id}")
        try:
            status = DecisionStatus(required_string(payload, "status"))
        except ValueError as error:
            raise AblationArtifactError(f"fixed action status is invalid: {message_id}") from error
        if status not in _ACTION_STATUSES or any(rule.result != status for rule in rules):
            raise AblationArtifactError(f"fixed action status does not match rule: {message_id}")
        urgency = required_string(payload, "urgency")
        if urgency not in {"immediate", "prompt", "routine"}:
            raise AblationArtifactError(f"fixed action urgency is invalid: {message_id}")

        steps = self._string_tuple(payload.get("steps"), "steps", message_id)
        source_refs = self._string_tuple(
            payload.get("source_refs"),
            "source references",
            message_id,
        )
        rule_source_refs = {source_ref for rule in rules for source_ref in rule.source_refs}
        if not set(source_refs).issubset(rule_source_refs & allowed_source_refs):
            raise AblationArtifactError(
                f"fixed action source reference is not declared by linked rule: {message_id}"
            )
        return AblationAction(
            message_id=message_id,
            status=status,
            urgency=urgency,  # type: ignore[arg-type]
            title=required_string(payload, "title"),
            steps=steps,
            source_refs=source_refs,
        )

    @staticmethod
    def _string_tuple(value: Any, label: str, message_id: str) -> tuple[str, ...]:
        if (
            not isinstance(value, list)
            or not value
            or not all(isinstance(item, str) and item.strip() for item in value)
        ):
            raise AblationArtifactError(
                f"fixed action {label} must be a non-empty string array: {message_id}"
            )
        normalized = tuple(item.strip() for item in value)
        if len(set(normalized)) != len(normalized):
            raise AblationArtifactError(f"fixed action {label} must be unique: {message_id}")
        return normalized


__all__ = [
    "AblationAction",
    "AblationActionCatalog",
    "AblationActionCatalogLoader",
]
