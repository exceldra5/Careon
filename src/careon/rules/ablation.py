"""Reviewerless clinical-rule loading restricted to explicit ablation artifacts."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from careon.api.contracts import DecisionStatus
from careon.artifacts.ablation import (
    AblationArtifactError,
    load_ablation_evidence_manifest,
    load_json_object,
    require_local_text_use,
    required_string,
)
from careon.rules.engine import Condition, Operator, Rule, RuleSet, RuleStatus


class AblationRuleSetLoader:
    """Load reviewed experiment rules without weakening the runtime artifact gate."""

    def load(self, rules_path: Path, manifest_path: Path) -> RuleSet:
        manifest = load_ablation_evidence_manifest(manifest_path)
        payload = load_json_object(rules_path)
        ruleset_version = required_string(payload, "ruleset_version")
        if not ruleset_version.endswith("-ablation"):
            raise AblationArtifactError("ruleset version must be explicitly marked ablation")
        review = payload.get("review")
        if not isinstance(review, dict) or review.get("status") != "approved":
            raise AblationArtifactError("ablation ruleset review status must be approved")

        allowed_source_refs: set[str] = set()
        for document in manifest.documents:
            try:
                require_local_text_use(document)
            except AblationArtifactError:
                continue
            allowed_source_refs.update(document.location_ids)

        raw_rules = payload.get("rules")
        if not isinstance(raw_rules, list) or not raw_rules:
            raise AblationArtifactError("ablation ruleset requires rules")
        rules = tuple(self._parse_rule(raw_rule, allowed_source_refs) for raw_rule in raw_rules)
        if not any(rule.status == RuleStatus.APPROVED for rule in rules):
            raise AblationArtifactError("ablation ruleset requires an approved rule")
        return RuleSet.approved(ruleset_version, rules)

    def _parse_rule(self, payload: Any, allowed_source_refs: set[str]) -> Rule:
        if not isinstance(payload, dict):
            raise AblationArtifactError("rule must be an object")
        rule_id = required_string(payload, "id")
        version = required_string(payload, "version")
        if not version.endswith("-ablation"):
            raise AblationArtifactError(f"rule version must be marked ablation: {rule_id}")
        try:
            status = RuleStatus(required_string(payload, "status"))
            result = DecisionStatus(required_string(payload, "result"))
        except ValueError as error:
            raise AblationArtifactError(f"rule enum value is invalid: {rule_id}") from error

        required_fields = self._string_tuple(payload.get("required_fields"), "required fields")
        source_refs = self._string_tuple(payload.get("source_refs"), "source references")
        self._validate_source_refs(source_refs, allowed_source_refs)

        raw_conditions = payload.get("conditions")
        if not isinstance(raw_conditions, list) or not raw_conditions:
            raise AblationArtifactError(f"rule requires conditions: {rule_id}")
        conditions = tuple(
            self._parse_condition(item, allowed_source_refs) for item in raw_conditions
        )
        condition_fields = {condition.field for condition in conditions}
        if not condition_fields.issubset(required_fields):
            raise AblationArtifactError(
                f"condition field is missing from required fields: {rule_id}"
            )
        if any(condition.source_ref not in source_refs for condition in conditions):
            raise AblationArtifactError(
                f"condition source reference is missing from rule source references: {rule_id}"
            )

        priority = payload.get("priority")
        if not isinstance(priority, int) or isinstance(priority, bool) or priority < 0:
            raise AblationArtifactError(f"rule priority is invalid: {rule_id}")
        return Rule(
            rule_id=rule_id,
            version=version,
            status=status,
            required_fields=required_fields,
            conditions=conditions,
            priority=priority,
            result=result,
            fixed_message_id=required_string(payload, "fixed_message_id"),
            source_refs=source_refs,
        )

    def _parse_condition(
        self,
        payload: Any,
        allowed_source_refs: set[str],
    ) -> Condition:
        if not isinstance(payload, dict):
            raise AblationArtifactError("condition must be an object")
        source_ref = required_string(payload, "source_ref")
        self._validate_source_refs((source_ref,), allowed_source_refs)
        try:
            operator = Operator(required_string(payload, "operator"))
        except ValueError as error:
            raise AblationArtifactError("condition operator is invalid") from error
        unit = payload.get("unit")
        if unit is not None and (not isinstance(unit, str) or not unit.strip()):
            raise AblationArtifactError("condition unit must be null or a non-empty string")
        return Condition(
            field=required_string(payload, "field"),
            operator=operator,
            value=payload.get("value"),
            unit=unit,
            source_ref=source_ref,
        )

    @staticmethod
    def _string_tuple(value: Any, label: str) -> tuple[str, ...]:
        if (
            not isinstance(value, list)
            or not value
            or not all(isinstance(item, str) and item.strip() for item in value)
        ):
            raise AblationArtifactError(f"rule {label} must be a non-empty string array")
        normalized = tuple(item.strip() for item in value)
        if len(set(normalized)) != len(normalized):
            raise AblationArtifactError(f"rule {label} must be unique")
        return normalized

    @staticmethod
    def _validate_source_refs(source_refs: tuple[str, ...], allowed: set[str]) -> None:
        unknown = tuple(sorted(set(source_refs) - allowed))
        if unknown:
            raise AblationArtifactError(f"unknown or unusable source reference: {unknown[0]}")


__all__ = ["AblationArtifactError", "AblationRuleSetLoader"]
