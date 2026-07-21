from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from careon.config import AppSettings
from scripts import build_ablation_rag, inspect_vector_db, run_multi_pghd_evaluation


class MultiPghdDefaultConfigurationTests(unittest.TestCase):
    def test_result_filename_must_match_the_scenario_suite_version(self) -> None:
        run_multi_pghd_evaluation.validate_output_version(
            Path("results/multi-pghd-v0.2-ollama-full.json"),
            "multi-pghd-v0.2-ablation",
        )

        with self.assertRaisesRegex(ValueError, "scenario suite version"):
            run_multi_pghd_evaluation.validate_output_version(
                Path("results/multi-pghd-v0.1-ollama-full.json"),
                "multi-pghd-v0.2-ablation",
            )

    def test_local_ablation_defaults_target_the_multi_pghd_index(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            settings = AppSettings.from_environment()

        self.assertEqual(
            "data/vector-db/local-ablation/multi-pghd-v0.2.sqlite3",
            str(settings.ablation_vector_database),
        )
        self.assertEqual(
            "CAREON_MULTI_PGHD_V01_ABLATION",
            settings.ablation_vector_index_id,
        )
        self.assertEqual(
            "multi-pghd-v0.2-ablation",
            settings.ablation_vector_index_version,
        )

    def test_build_and_inspection_scripts_share_the_same_multi_pghd_defaults(self) -> None:
        self.assertEqual(
            "multi-pghd-v0.2.json",
            run_multi_pghd_evaluation.DEFAULT_SCENARIOS.name,
        )
        self.assertEqual(
            "multi-pghd-v0.1.json",
            build_ablation_rag.DEFAULT_MANIFEST.name,
        )
        self.assertEqual(
            "multi-pghd-sections-v0.1.json",
            build_ablation_rag.DEFAULT_SECTIONS.name,
        )
        self.assertEqual(
            "multi-pghd-v0.2.sqlite3",
            build_ablation_rag.DEFAULT_DATABASE.name,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_DATABASE,
            inspect_vector_db.DEFAULT_DATABASE,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_INDEX_ID,
            inspect_vector_db.DEFAULT_INDEX_ID,
        )
        self.assertEqual(
            "CAREON_MULTI_PGHD_V01_ABLATION",
            build_ablation_rag.DEFAULT_INDEX_ID,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_MANIFEST,
            run_multi_pghd_evaluation.DEFAULT_MANIFEST,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_SECTIONS,
            run_multi_pghd_evaluation.DEFAULT_SECTIONS,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_DATABASE,
            run_multi_pghd_evaluation.DEFAULT_DATABASE,
        )
        self.assertEqual(
            build_ablation_rag.DEFAULT_INDEX_ID,
            run_multi_pghd_evaluation.DEFAULT_INDEX_ID,
        )


if __name__ == "__main__":
    unittest.main()
