"""Clinically neutral, deterministic rule evaluation core."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from careon.api.contracts import DecisionStatus


class Operator(StrEnum):
    EQ = "eq"
    NEQ = "neq"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    CONTAINS = "contains"
    PRESENT = "present"


class RuleStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    RETIRED = "retired"


@dataclass(frozen=True)
class Condition:
    field: str
    operator: Operator
    value: Any
    source_ref: str
    unit: str | None = None


@dataclass(frozen=True)
class Rule:
    rule_id: str
    version: str
    status: RuleStatus
    required_fields: tuple[str, ...]
    conditions: tuple[Condition, ...]
    priority: int
    result: DecisionStatus
    fixed_message_id: str
    source_refs: tuple[str, ...]

    def __post_init__(self) -> None:
        allowed_results = {
            DecisionStatus.URGENT_EVALUATION,
            DecisionStatus.CONTACT_CLINICIAN,
            DecisionStatus.NEEDS_INFO,
            DecisionStatus.SELF_CARE,
        }
        if self.result not in allowed_results:
            raise ValueError("rule result must be a deterministic rule-engine status")


@dataclass(frozen=True)
class RuleSet:
    version: str
    status: RuleStatus
    rules: tuple[Rule, ...]

    @classmethod
    def approved(cls, version: str, rules: tuple[Rule, ...]) -> RuleSet:
        return cls(version=version, status=RuleStatus.APPROVED, rules=rules)


@dataclass(frozen=True)
class RuleHit:
    rule_id: str
    rule_version: str
    result: DecisionStatus
    priority: int
    fixed_message_id: str
    source_refs: tuple[str, ...]


@dataclass(frozen=True)
class RuleEvaluation:
    status: DecisionStatus
    ruleset_version: str
    hits: tuple[RuleHit, ...] = ()
    missing_fields: tuple[str, ...] = ()
    fixed_message_id: str | None = None
    abstention_reason: str | None = None
    blockers: tuple[str, ...] = ()
    candidate_rule_ids: tuple[str, ...] = ()
    excluded_rule_ids: tuple[str, ...] = ()

    @property
    def blocker_codes(self) -> tuple[str, ...]:
        return self.blockers


_SEVERITY = {
    DecisionStatus.URGENT_EVALUATION: 3,
    DecisionStatus.CONTACT_CLINICIAN: 2,
    DecisionStatus.NEEDS_INFO: 1,
    DecisionStatus.SELF_CARE: 0,
}


class _ConditionTypeMismatch(Exception):
    pass


class DeterministicRuleEngine:
    """Evaluate only approved rules with an explicit operator whitelist."""

    def evaluate(self, observation: dict[str, Any], ruleset: RuleSet) -> RuleEvaluation:
        if ruleset.status != RuleStatus.APPROVED:
            return RuleEvaluation(
                status=DecisionStatus.CONFIGURATION_BLOCKED,
                ruleset_version=ruleset.version,
                blockers=("ruleset_not_approved",),
            )

        active_rules = tuple(rule for rule in ruleset.rules if rule.status == RuleStatus.APPROVED)
        if not active_rules:
            return RuleEvaluation(
                status=DecisionStatus.CONFIGURATION_BLOCKED,
                ruleset_version=ruleset.version,
                blockers=("no_approved_rules",),
            )

        candidate_rules: list[Rule] = []
        unanchored_rules: list[Rule] = []
        excluded_rule_ids: set[str] = set()
        type_mismatch = False

        for rule in active_rules:
            anchored = False
            incompatible = False
            for condition in rule.conditions:
                observed = observation.get(condition.field)
                if observed is None:
                    continue
                anchored = True
                try:
                    if not self._condition_matches(condition, observation):
                        incompatible = True
                        break
                except _ConditionTypeMismatch:
                    type_mismatch = True
                    incompatible = True
                    break
            if incompatible:
                excluded_rule_ids.add(rule.rule_id)
            elif anchored:
                candidate_rules.append(rule)
            else:
                unanchored_rules.append(rule)

        has_known_rule_fact = any(
            observation.get(condition.field) is not None
            for rule in active_rules
            for condition in rule.conditions
        )
        if candidate_rules or has_known_rule_fact:
            excluded_rule_ids.update(rule.rule_id for rule in unanchored_rules)
        else:
            candidate_rules.extend(unanchored_rules)

        hits: list[RuleHit] = []
        missing_fields: set[str] = set()
        incomplete_rules: list[tuple[DecisionStatus, set[str]]] = []
        for rule in candidate_rules:
            missing_for_rule = {
                field
                for field in rule.required_fields
                if field not in observation or observation[field] is None
            }
            if missing_for_rule:
                missing_fields.update(missing_for_rule)
                incomplete_rules.append((rule.result, missing_for_rule))
                continue
            try:
                matches = all(
                    self._condition_matches(condition, observation) for condition in rule.conditions
                )
            except _ConditionTypeMismatch:
                type_mismatch = True
                continue
            if matches:
                hits.append(
                    RuleHit(
                        rule_id=rule.rule_id,
                        rule_version=rule.version,
                        result=rule.result,
                        priority=rule.priority,
                        fixed_message_id=rule.fixed_message_id,
                        source_refs=rule.source_refs,
                    )
                )

        ordered_hits = tuple(
            sorted(
                hits,
                key=lambda hit: (-_SEVERITY[hit.result], -hit.priority, hit.rule_id),
            )
        )
        candidate_rule_ids = tuple(sorted(rule.rule_id for rule in candidate_rules))
        excluded_ids = tuple(sorted(excluded_rule_ids))
        if ordered_hits and ordered_hits[0].result == DecisionStatus.URGENT_EVALUATION:
            return self._from_hits(
                ruleset.version,
                ordered_hits,
                candidate_rule_ids,
                excluded_ids,
            )
        if type_mismatch:
            return RuleEvaluation(
                status=DecisionStatus.ABSTAIN,
                ruleset_version=ruleset.version,
                abstention_reason="condition_type_mismatch",
                blockers=("condition_type_mismatch",),
                candidate_rule_ids=candidate_rule_ids,
                excluded_rule_ids=excluded_ids,
            )
        if ordered_hits:
            winner_severity = _SEVERITY[ordered_hits[0].result]
            higher_risk_missing = {
                field
                for result, fields in incomplete_rules
                if _SEVERITY[result] > winner_severity
                for field in fields
            }
            if higher_risk_missing:
                return RuleEvaluation(
                    status=DecisionStatus.NEEDS_INFO,
                    ruleset_version=ruleset.version,
                    missing_fields=tuple(sorted(higher_risk_missing)),
                    candidate_rule_ids=candidate_rule_ids,
                    excluded_rule_ids=excluded_ids,
                )
            return self._from_hits(
                ruleset.version,
                ordered_hits,
                candidate_rule_ids,
                excluded_ids,
            )
        if missing_fields:
            return RuleEvaluation(
                status=DecisionStatus.NEEDS_INFO,
                ruleset_version=ruleset.version,
                missing_fields=tuple(sorted(missing_fields)),
                candidate_rule_ids=candidate_rule_ids,
                excluded_rule_ids=excluded_ids,
            )
        return RuleEvaluation(
            status=DecisionStatus.ABSTAIN,
            ruleset_version=ruleset.version,
            abstention_reason="no_rule_match",
            candidate_rule_ids=candidate_rule_ids,
            excluded_rule_ids=excluded_ids,
        )

    @staticmethod
    def _from_hits(
        ruleset_version: str,
        hits: tuple[RuleHit, ...],
        candidate_rule_ids: tuple[str, ...],
        excluded_rule_ids: tuple[str, ...],
    ) -> RuleEvaluation:
        winner = hits[0]
        return RuleEvaluation(
            status=winner.result,
            ruleset_version=ruleset_version,
            hits=hits,
            fixed_message_id=winner.fixed_message_id,
            candidate_rule_ids=candidate_rule_ids,
            excluded_rule_ids=excluded_rule_ids,
        )

    def _condition_matches(self, condition: Condition, observation: dict[str, Any]) -> bool:
        observed = observation.get(condition.field)
        if condition.unit is not None:
            if not isinstance(observed, dict):
                raise _ConditionTypeMismatch
            if observed.get("unit") != condition.unit:
                raise _ConditionTypeMismatch
            observed = observed.get("value")

        expected = condition.value
        try:
            match condition.operator:
                case Operator.EQ:
                    return observed == expected
                case Operator.NEQ:
                    return observed != expected
                case Operator.GT:
                    return observed > expected
                case Operator.GTE:
                    return observed >= expected
                case Operator.LT:
                    return observed < expected
                case Operator.LTE:
                    return observed <= expected
                case Operator.CONTAINS:
                    return expected in observed
                case Operator.PRESENT:
                    return (observed is not None) is bool(expected)
        except (TypeError, ValueError) as error:
            raise _ConditionTypeMismatch from error
        raise _ConditionTypeMismatch
