from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_harness import (
    validate_json_schema,
    validate_repository,
    validate_skill,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class RepositoryValidationTests(unittest.TestCase):
    def test_repository_structure_passes_but_product_readiness_is_blocked(self) -> None:
        report = validate_repository(REPOSITORY_ROOT)

        self.assertEqual([], report.errors)
        self.assertTrue(report.readiness_blockers)
        blockers = " ".join(report.readiness_blockers)
        self.assertIn("approved evidence manifest", blockers)
        self.assertIn("approved clinical rules", blockers)
        self.assertIn("medically approved Golden scenarios", blockers)

    def test_repository_missing_contract_files_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            report = validate_repository(Path(temporary_directory))

        messages = " ".join(issue.message for issue in report.errors)
        self.assertIn("AGENTS.md", messages)
        self.assertIn("team-spec.md", messages)
        self.assertIn("00_scope.md", messages)

    def test_skill_without_frontmatter_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_path = Path(temporary_directory) / "SKILL.md"
            skill_path.write_text("# Missing frontmatter\n", encoding="utf-8")

            issues = validate_skill(skill_path)

        self.assertTrue(any("frontmatter" in issue.message for issue in issues))

    def test_skill_requires_selection_and_output_contract_sections(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_path = Path(temporary_directory) / "SKILL.md"
            skill_path.write_text(
                "---\nname: sample\ndescription: sample skill\n---\n\n# Sample\n",
                encoding="utf-8",
            )

            issues = validate_skill(skill_path)

        messages = " ".join(issue.message for issue in issues)
        self.assertIn("## When to Use", messages)
        self.assertIn("## Outputs", messages)

    def test_skill_requires_name_and_description_frontmatter_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            skill_path = Path(temporary_directory) / "SKILL.md"
            skill_path.write_text(
                "---\nname: sample\n---\n\n## When to Use\n\n- sample\n\n## Outputs\n\n- sample\n",
                encoding="utf-8",
            )

            issues = validate_skill(skill_path)

        self.assertTrue(any("description" in issue.message for issue in issues))

    def test_malformed_json_schema_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            schema_path = Path(temporary_directory) / "broken.schema.json"
            schema_path.write_text("{not-json}", encoding="utf-8")

            issues = validate_json_schema(schema_path)

        self.assertTrue(any("valid JSON" in issue.message for issue in issues))

    def test_json_schema_requires_identity_and_required_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            schema_path = Path(temporary_directory) / "weak.schema.json"
            schema_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")

            issues = validate_json_schema(schema_path)

        messages = " ".join(issue.message for issue in issues)
        self.assertIn("$schema", messages)
        self.assertIn("$id", messages)
        self.assertIn("required", messages)

    def test_json_schema_requires_object_root(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            schema_path = Path(temporary_directory) / "array.schema.json"
            schema_path.write_text(
                json.dumps(
                    {
                        "$schema": "https://json-schema.org/draft/2020-12/schema",
                        "$id": "https://careon.local/schemas/array.schema.json",
                        "type": "array",
                        "required": ["id"],
                    }
                ),
                encoding="utf-8",
            )

            issues = validate_json_schema(schema_path)

        self.assertTrue(any("object" in issue.message for issue in issues))


if __name__ == "__main__":
    unittest.main()
