#!/usr/bin/env python3
"""Validate the CareON agent harness without claiming clinical readiness."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


WORKFLOW_SKILLS = (
    ".agents/skills/careon-orchestrator/SKILL.md",
    ".agents/skills/careon-safety-evaluator/SKILL.md",
    ".agents/skills/clinical-safety-spec/SKILL.md",
)
SCHEMAS = (
    "docs/harness/careon/schemas/clinical-rule.schema.json",
    "docs/harness/careon/schemas/evidence-manifest.schema.json",
    "docs/harness/careon/schemas/golden-scenario.schema.json",
    "docs/harness/careon/schemas/phase-review.schema.json",
)
TEMPLATES = (
    "docs/harness/careon/templates/approval-record.md",
    "docs/harness/careon/templates/clinical-rule.yaml",
    "docs/harness/careon/templates/evidence-manifest.yaml",
    "docs/harness/careon/templates/golden-scenarios.jsonl",
    "docs/harness/careon/templates/phase-review.md",
)
CONTRACT_FILES = (
    "AGENTS.md",
    "docs/harness/careon/team-spec.md",
    "_workspace/00_scope.md",
)


@dataclass(frozen=True)
class ValidationIssue:
    path: str
    message: str


@dataclass
class ValidationReport:
    errors: list[ValidationIssue] = field(default_factory=list)
    readiness_blockers: list[str] = field(default_factory=list)


def _issue(path: Path, message: str) -> ValidationIssue:
    return ValidationIssue(path=str(path), message=message)


def _read_text(path: Path) -> tuple[str | None, list[ValidationIssue]]:
    try:
        return path.read_text(encoding="utf-8"), []
    except (OSError, UnicodeError) as error:
        return None, [_issue(path, f"file could not be read as UTF-8: {error}")]


def validate_skill(path: Path) -> list[ValidationIssue]:
    """Check the small, deterministic contract required of workflow skills."""

    text, issues = _read_text(path)
    if text is None:
        return issues

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        issues.append(_issue(path, "skill must start with YAML frontmatter"))
        frontmatter_lines: list[str] = []
    else:
        try:
            closing_index = next(
                index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---"
            )
            frontmatter_lines = lines[1:closing_index]
        except StopIteration:
            issues.append(_issue(path, "skill frontmatter must have a closing delimiter"))
            frontmatter_lines = []

    frontmatter: dict[str, str] = {}
    for line in frontmatter_lines:
        key, separator, value = line.partition(":")
        if separator:
            frontmatter[key.strip()] = value.strip()

    for field_name in ("name", "description"):
        if not frontmatter.get(field_name):
            issues.append(_issue(path, f"skill frontmatter requires non-empty {field_name}"))

    for heading in ("## When to Use", "## Outputs"):
        if heading not in lines:
            issues.append(_issue(path, f"skill requires exact section heading: {heading}"))

    return issues


def validate_json_schema(path: Path) -> list[ValidationIssue]:
    """Check repository schema identity and object-root invariants."""

    text, issues = _read_text(path)
    if text is None:
        return issues

    try:
        schema: Any = json.loads(text)
    except json.JSONDecodeError as error:
        return [_issue(path, f"schema must be valid JSON: {error.msg} at line {error.lineno}")]

    if not isinstance(schema, dict):
        return [_issue(path, "schema root must be a JSON object")]

    for field_name in ("$schema", "$id", "required"):
        if field_name not in schema:
            issues.append(_issue(path, f"schema requires root field {field_name}"))

    if schema.get("type") != "object":
        issues.append(_issue(path, "schema root type must be object"))

    required = schema.get("required")
    if required is not None and (
        not isinstance(required, list)
        or not required
        or not all(isinstance(item, str) and item for item in required)
    ):
        issues.append(_issue(path, "schema root required must be a non-empty string array"))

    return issues


def _require_file(root: Path, relative_path: str) -> list[ValidationIssue]:
    path = root / relative_path
    if path.is_file():
        return []
    return [_issue(path, f"required harness file is missing: {Path(relative_path).name}")]


def _review_passed(path: Path) -> bool:
    """Return true only for an explicit human-review pass record."""

    text, _ = _read_text(path)
    if text is None:
        return False
    normalized_lines = {line.strip().lower() for line in text.splitlines()}
    return "- status: `pass`" in normalized_lines or "status: pass" in normalized_lines


def validate_repository(root: Path) -> ValidationReport:
    """Validate structure and report product readiness as a separate concern."""

    root = root.resolve()
    report = ValidationReport()

    for relative_path in (*CONTRACT_FILES, *TEMPLATES):
        report.errors.extend(_require_file(root, relative_path))

    for relative_path in WORKFLOW_SKILLS:
        path = root / relative_path
        missing = _require_file(root, relative_path)
        report.errors.extend(missing)
        if not missing:
            report.errors.extend(validate_skill(path))

    for relative_path in SCHEMAS:
        path = root / relative_path
        missing = _require_file(root, relative_path)
        report.errors.extend(missing)
        if not missing:
            report.errors.extend(validate_json_schema(path))

    readiness_gates = (
        (
            "_workspace/01_evidence_manifest_review.md",
            "approved evidence manifest is missing; runtime must remain configuration_blocked",
        ),
        (
            "_workspace/02_clinical_rules_review.md",
            "approved clinical rules are missing; runtime must remain configuration_blocked",
        ),
        (
            "_workspace/03_contract_review.md",
            "medically approved Golden scenarios are missing; Phase 3 remains blocked",
        ),
    )
    for relative_path, blocker in readiness_gates:
        if not _review_passed(root / relative_path):
            report.readiness_blockers.append(blocker)

    return report


def main(argv: list[str] | None = None) -> int:
    arguments = argv if argv is not None else sys.argv[1:]
    root = Path(arguments[0]) if arguments else Path(__file__).resolve().parents[1]
    report = validate_repository(root)

    if report.errors:
        print("Harness structure: fail")
        for issue in report.errors:
            print(f"ERROR {issue.path}: {issue.message}")
    else:
        print("Harness structure: pass")

    if report.readiness_blockers:
        print("Product readiness: blocked")
        for blocker in report.readiness_blockers:
            print(f"BLOCKER {blocker}")
    else:
        print("Product readiness: pass")

    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
