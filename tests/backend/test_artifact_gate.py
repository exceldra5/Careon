from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from careon.artifacts.gate import GateStatus, RuntimeArtifactGate

REQUIRED_KINDS = ("evidence_manifest", "clinical_rules", "golden_scenarios")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class RuntimeArtifactGateTests(unittest.TestCase):
    def _write_activation_manifest(
        self,
        root: Path,
        *,
        omitted_kind: str | None = None,
        status_by_kind: dict[str, str] | None = None,
        hash_by_kind: dict[str, str] | None = None,
    ) -> Path:
        artifacts = []
        for kind in REQUIRED_KINDS:
            if kind == omitted_kind:
                continue
            artifact_path = root / f"{kind}.json"
            artifact_path.write_text(f'{{"fixture":"{kind}"}}\n', encoding="utf-8")
            artifacts.append(
                {
                    "kind": kind,
                    "artifact_id": f"FIXTURE_{kind.upper()}",
                    "version": "fixture-v1",
                    "status": (status_by_kind or {}).get(kind, "approved"),
                    "path": artifact_path.name,
                    "sha256": (hash_by_kind or {}).get(kind, _sha256(artifact_path)),
                    "approval": {
                        "reviewer": "synthetic-reviewer",
                        "reviewed_at": "2000-01-01",
                    },
                }
            )
        manifest_path = root / "activation.json"
        manifest_path.write_text(
            json.dumps({"activation_version": "fixture-v1", "artifacts": artifacts}),
            encoding="utf-8",
        )
        return manifest_path

    def test_missing_activation_manifest_is_configuration_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)

            result = RuntimeArtifactGate(root).evaluate(root / "missing.json")

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("activation_manifest_missing", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_all_required_approved_artifacts_activate_atomically(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.ACTIVE, result.status)
        self.assertEqual(set(REQUIRED_KINDS), {item.kind.value for item in result.active_artifacts})
        self.assertEqual((), result.blockers)

    def test_missing_required_artifact_blocks_every_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(
                root,
                omitted_kind="golden_scenarios",
            )

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("required_artifact_missing", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_draft_artifact_blocks_every_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(
                root,
                status_by_kind={"clinical_rules": "draft"},
            )

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_not_approved", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_hash_mismatch_blocks_every_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(
                root,
                hash_by_kind={"evidence_manifest": "0" * 64},
            )

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_hash_mismatch", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_artifact_path_outside_root_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            payload["artifacts"][0]["path"] = "../outside.json"
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_path_invalid", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_invalid_manifest_json_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = root / "activation.json"
            manifest_path.write_text("{invalid-json}", encoding="utf-8")

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("activation_manifest_invalid", result.blocker_codes)

    def test_missing_approval_metadata_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            payload["artifacts"][0]["approval"] = {"reviewer": "", "reviewed_at": None}
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("approval_metadata_missing", result.blocker_codes)

    def test_duplicate_artifact_kind_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            payload["artifacts"].append(payload["artifacts"][0].copy())
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_kind_duplicate", result.blocker_codes)
        self.assertEqual((), result.active_artifacts)

    def test_unknown_artifact_kind_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            payload["artifacts"][0]["kind"] = "unknown_fixture_kind"
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_kind_invalid", result.blocker_codes)

    def test_missing_artifact_file_is_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            manifest_path = self._write_activation_manifest(root)
            (root / "clinical_rules.json").unlink()

            result = RuntimeArtifactGate(root).evaluate(manifest_path)

        self.assertEqual(GateStatus.CONFIGURATION_BLOCKED, result.status)
        self.assertIn("artifact_file_missing", result.blocker_codes)


if __name__ == "__main__":
    unittest.main()
