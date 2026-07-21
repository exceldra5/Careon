from __future__ import annotations

import unittest
from pathlib import Path

from careon.api.contracts import DecisionStatus
from careon.rules.ablation import AblationRuleSetLoader
from careon.rules.engine import (
    Condition,
    DeterministicRuleEngine,
    Operator,
    Rule,
    RuleSet,
    RuleStatus,
)

ROOT = Path(__file__).resolve().parents[2]
ABLATION_RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
ABLATION_MANIFEST = ROOT / "data/evidence/manifest/ablation/fever-infection-v0.1.json"


def _rule(
    rule_id: str,
    *,
    result: DecisionStatus = DecisionStatus.CONTACT_CLINICIAN,
    priority: int = 0,
    condition: Condition | None = None,
    status: RuleStatus = RuleStatus.APPROVED,
) -> Rule:
    active_condition = condition or Condition(
        field="signal_a",
        operator=Operator.EQ,
        value="fixture-match",
        source_ref="FIXTURE_DOC#section-a",
    )
    return Rule(
        rule_id=rule_id,
        version="fixture-v1",
        status=status,
        required_fields=(active_condition.field,),
        conditions=(active_condition,),
        priority=priority,
        result=result,
        fixed_message_id=f"MESSAGE_{rule_id}",
        source_refs=("FIXTURE_DOC#section-a",),
    )


class DeterministicRuleEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = DeterministicRuleEngine()

    def test_unapproved_ruleset_is_configuration_blocked(self) -> None:
        ruleset = RuleSet(
            version="fixture-v1",
            status=RuleStatus.DRAFT,
            rules=(_rule("RULE_TEST_001"),),
        )

        result = self.engine.evaluate({"signal_a": "fixture-match"}, ruleset)

        self.assertEqual(DecisionStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("ruleset_not_approved", result.blocker_codes)
        self.assertEqual((), result.hits)

    def test_missing_required_field_returns_needs_info(self) -> None:
        ruleset = RuleSet.approved("fixture-v1", (_rule("RULE_TEST_001"),))

        result = self.engine.evaluate({}, ruleset)

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(("signal_a",), result.missing_fields)
        self.assertEqual((), result.hits)

    def test_known_false_condition_prunes_rule_before_collecting_missing_fields(
        self,
    ) -> None:
        alpha = Rule(
            rule_id="RULE_ALPHA",
            version="fixture-v1",
            status=RuleStatus.APPROVED,
            required_fields=("branch", "alpha_detail"),
            conditions=(
                Condition("branch", Operator.EQ, "alpha", "FIXTURE_DOC#alpha"),
                Condition("alpha_detail", Operator.EQ, True, "FIXTURE_DOC#alpha"),
            ),
            priority=0,
            result=DecisionStatus.CONTACT_CLINICIAN,
            fixed_message_id="MESSAGE_ALPHA",
            source_refs=("FIXTURE_DOC#alpha",),
        )
        beta = Rule(
            rule_id="RULE_BETA",
            version="fixture-v1",
            status=RuleStatus.APPROVED,
            required_fields=("branch", "beta_detail"),
            conditions=(
                Condition("branch", Operator.EQ, "beta", "FIXTURE_DOC#beta"),
                Condition("beta_detail", Operator.EQ, True, "FIXTURE_DOC#beta"),
            ),
            priority=0,
            result=DecisionStatus.CONTACT_CLINICIAN,
            fixed_message_id="MESSAGE_BETA",
            source_refs=("FIXTURE_DOC#beta",),
        )

        result = self.engine.evaluate(
            {"branch": "alpha"},
            RuleSet.approved("fixture-v1", (alpha, beta)),
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(("alpha_detail",), result.missing_fields)
        self.assertEqual(("RULE_ALPHA",), result.candidate_rule_ids)
        self.assertEqual(("RULE_BETA",), result.excluded_rule_ids)

    def test_false_anchored_rule_does_not_open_an_unrelated_rule_branch(self) -> None:
        signal_a = _rule("RULE_SIGNAL_A")
        signal_b = _rule(
            "RULE_SIGNAL_B",
            condition=Condition(
                field="signal_b",
                operator=Operator.EQ,
                value=True,
                source_ref="FIXTURE_DOC#section-b",
            ),
        )

        result = self.engine.evaluate(
            {"signal_a": "not-a-match"},
            RuleSet.approved("fixture-v1", (signal_a, signal_b)),
        )

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("no_rule_match", result.abstention_reason)
        self.assertEqual((), result.missing_fields)
        self.assertEqual((), result.candidate_rule_ids)
        self.assertEqual(
            ("RULE_SIGNAL_A", "RULE_SIGNAL_B"),
            result.excluded_rule_ids,
        )

    def test_higher_risk_result_wins_over_higher_numeric_priority(self) -> None:
        ruleset = RuleSet.approved(
            "fixture-v1",
            (
                _rule(
                    "RULE_TEST_CONTACT",
                    result=DecisionStatus.CONTACT_CLINICIAN,
                    priority=999,
                ),
                _rule(
                    "RULE_TEST_URGENT",
                    result=DecisionStatus.URGENT_EVALUATION,
                    priority=0,
                ),
            ),
        )

        result = self.engine.evaluate({"signal_a": "fixture-match"}, ruleset)

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual("MESSAGE_RULE_TEST_URGENT", result.fixed_message_id)
        self.assertEqual(
            ("RULE_TEST_URGENT", "RULE_TEST_CONTACT"),
            tuple(hit.rule_id for hit in result.hits),
        )

    def test_supported_operators_are_deterministic(self) -> None:
        cases = (
            (Operator.EQ, "x", "x"),
            (Operator.NEQ, "x", "y"),
            (Operator.GT, 5, 4),
            (Operator.GTE, 5, 5),
            (Operator.LT, 4, 5),
            (Operator.LTE, 5, 5),
            (Operator.CONTAINS, "fixture-token", "token"),
            (Operator.CONTAINS, ["alpha", "beta"], "beta"),
            (Operator.PRESENT, "anything", True),
        )
        for index, (operator, observed, expected) in enumerate(cases):
            with self.subTest(operator=operator, observed=observed):
                condition = Condition(
                    field="signal_a",
                    operator=operator,
                    value=expected,
                    source_ref="FIXTURE_DOC#operators",
                )
                ruleset = RuleSet.approved(
                    "fixture-v1",
                    (_rule(f"RULE_TEST_{index:03d}", condition=condition),),
                )

                result = self.engine.evaluate({"signal_a": observed}, ruleset)

                self.assertEqual(DecisionStatus.CONTACT_CLINICIAN, result.status)

    def test_condition_type_mismatch_abstains_instead_of_downgrading(self) -> None:
        condition = Condition(
            field="signal_a",
            operator=Operator.GT,
            value=5,
            source_ref="FIXTURE_DOC#type-check",
        )
        ruleset = RuleSet.approved(
            "fixture-v1",
            (_rule("RULE_TEST_TYPE", condition=condition),),
        )

        result = self.engine.evaluate({"signal_a": "not-numeric"}, ruleset)

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertIn("condition_type_mismatch", result.blocker_codes)
        self.assertEqual((), result.hits)

    def test_retired_rule_is_excluded_from_evaluation(self) -> None:
        retired = _rule(
            "RULE_TEST_RETIRED",
            result=DecisionStatus.URGENT_EVALUATION,
            status=RuleStatus.RETIRED,
        )
        approved = _rule("RULE_TEST_ACTIVE")
        ruleset = RuleSet.approved("fixture-v1", (retired, approved))

        result = self.engine.evaluate({"signal_a": "fixture-match"}, ruleset)

        self.assertEqual(DecisionStatus.CONTACT_CLINICIAN, result.status)
        self.assertEqual(("RULE_TEST_ACTIVE",), tuple(hit.rule_id for hit in result.hits))

    def test_no_matching_rule_abstains(self) -> None:
        ruleset = RuleSet.approved("fixture-v1", (_rule("RULE_TEST_001"),))

        result = self.engine.evaluate({"signal_a": "fixture-no-match"}, ruleset)

        self.assertEqual(DecisionStatus.ABSTAIN, result.status)
        self.assertEqual("no_rule_match", result.abstention_reason)

    def test_reviewed_self_care_rule_is_part_of_deterministic_decision_scope(self) -> None:
        ruleset = RuleSet.approved(
            "fixture-v1",
            (_rule("RULE_TEST_SELF_CARE", result=DecisionStatus.SELF_CARE),),
        )

        result = self.engine.evaluate({"signal_a": "fixture-match"}, ruleset)

        self.assertEqual(DecisionStatus.SELF_CARE, result.status)
        self.assertEqual(("RULE_TEST_SELF_CARE",), tuple(hit.rule_id for hit in result.hits))

    def test_incomplete_urgent_candidate_blocks_lower_risk_self_care_hit(self) -> None:
        self_care = Rule(
            rule_id="RULE_SELF_CARE",
            version="fixture-v1",
            status=RuleStatus.APPROVED,
            required_fields=("fatigue_score",),
            conditions=(
                Condition(
                    "fatigue_score",
                    Operator.LTE,
                    3,
                    "FIXTURE_DOC#self-care",
                ),
            ),
            priority=10,
            result=DecisionStatus.SELF_CARE,
            fixed_message_id="MESSAGE_SELF_CARE",
            source_refs=("FIXTURE_DOC#self-care",),
        )
        urgent = Rule(
            rule_id="RULE_URGENT",
            version="fixture-v1",
            status=RuleStatus.APPROVED,
            required_fields=("fever_present", "neutropenia_present"),
            conditions=(
                Condition("fever_present", Operator.EQ, True, "FIXTURE_DOC#urgent"),
                Condition(
                    "neutropenia_present",
                    Operator.EQ,
                    True,
                    "FIXTURE_DOC#urgent",
                ),
            ),
            priority=100,
            result=DecisionStatus.URGENT_EVALUATION,
            fixed_message_id="MESSAGE_URGENT",
            source_refs=("FIXTURE_DOC#urgent",),
        )

        result = self.engine.evaluate(
            {"fatigue_score": 3, "fever_present": True},
            RuleSet.approved("fixture-v1", (self_care, urgent)),
        )

        self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
        self.assertEqual(("neutropenia_present",), result.missing_fields)
        self.assertEqual((), result.hits)

    def test_rule_rejects_non_action_abstention_as_rule_output(self) -> None:
        with self.assertRaisesRegex(ValueError, "rule result"):
            _rule("RULE_TEST_UNSUPPORTED", result=DecisionStatus.ABSTAIN)


class FeverInfectionRuleRegressionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = DeterministicRuleEngine()
        self.ruleset = AblationRuleSetLoader().load(ABLATION_RULES, ABLATION_MANIFEST)

    def test_each_reviewed_rule_has_positive_negative_and_missing_behavior(self) -> None:
        self.assertEqual(5, len(self.ruleset.rules))
        for rule in self.ruleset.rules:
            with self.subTest(rule=rule.rule_id, case="positive"):
                positive = {condition.field: condition.value for condition in rule.conditions}
                result = self.engine.evaluate(
                    positive,
                    RuleSet.approved(self.ruleset.version, (rule,)),
                )
                self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
                self.assertEqual((rule.rule_id,), tuple(hit.rule_id for hit in result.hits))

            with self.subTest(rule=rule.rule_id, case="negative"):
                negative = dict(positive)
                negative[rule.conditions[0].field] = False
                result = self.engine.evaluate(
                    negative,
                    RuleSet.approved(self.ruleset.version, (rule,)),
                )
                self.assertEqual(DecisionStatus.ABSTAIN, result.status)
                self.assertEqual((rule.rule_id,), result.excluded_rule_ids)

            with self.subTest(rule=rule.rule_id, case="missing"):
                missing = dict(positive)
                missing_field = rule.required_fields[-1]
                missing.pop(missing_field)
                result = self.engine.evaluate(
                    missing,
                    RuleSet.approved(self.ruleset.version, (rule,)),
                )
                self.assertEqual(DecisionStatus.NEEDS_INFO, result.status)
                self.assertEqual((missing_field,), result.missing_fields)

    def test_specific_induction_rule_wins_while_preserving_general_urgent_hit(self) -> None:
        result = self.engine.evaluate(
            {
                "fever_present": True,
                "neutropenia_from_cancer_therapy": True,
                "induction_therapy_for_acute_leukemia": True,
                "outpatient_management_planned": True,
            },
            self.ruleset,
        )

        self.assertEqual(DecisionStatus.URGENT_EVALUATION, result.status)
        self.assertEqual(
            "FN_ACUTE_LEUKEMIA_INDUCTION_OUTPATIENT_REVIEW",
            result.hits[0].rule_id,
        )
        self.assertIn(
            "FN_FEVER_NEUTROPENIA_EVALUATION",
            {hit.rule_id for hit in result.hits},
        )


if __name__ == "__main__":
    unittest.main()
