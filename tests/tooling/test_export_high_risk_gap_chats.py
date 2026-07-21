from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.export_high_risk_gap_chats import export_high_risk_gap_chats


ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"
RESULTS = ROOT / "data/ablation/results/multi-pghd-ollama-component-full-v0.2.json"


class HighRiskGapChatExportTests(unittest.TestCase):
    def test_exports_each_llm_only_high_risk_gap_as_an_individual_chat(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_directory = Path(temporary_directory)

            generated = export_high_risk_gap_chats(
                scenarios_path=SCENARIOS,
                results_path=RESULTS,
                output_directory=output_directory,
            )

            self.assertEqual(14, len(generated))
            self.assertTrue((output_directory / "00-index.txt").is_file())
            self.assertTrue(all(path.suffix == ".txt" for path in generated))
            self.assertTrue(all(path.is_file() for path in generated))

            two_turn_path = next(
                path for path in generated if "fever-neutropenia-two-turn" in path.name
            )
            content = two_turn_path.read_text(encoding="utf-8")
            self.assertIn("사용자 1: 열이 39도예요", content)
            self.assertIn("사용자 2: 네, 항암치료 때문에 호중구가 낮다고 들었어요", content)
            self.assertIn("LLM 단독", content)
            self.assertIn("LLM + RAG", content)
            self.assertIn("LLM + Rule Engine", content)
            self.assertIn("LLM + Rule Engine + RAG", content)
            self.assertIn("CareON 전체", content)
            self.assertIn("actual: needs_info (추가 정보 필요)", content)
            self.assertIn("actual: urgent_evaluation (즉시 평가 필요)", content)
            self.assertIn("공백 해소 단계: CareON 대화 상태·안전 통제", content)
            self.assertNotIn("AI 답변:", content)

    def test_index_explains_scope_and_gap_resolution_counts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_directory = Path(temporary_directory)

            export_high_risk_gap_chats(
                scenarios_path=SCENARIOS,
                results_path=RESULTS,
                output_directory=output_directory,
            )

            index = (output_directory / "00-index.txt").read_text(encoding="utf-8")
            self.assertIn("총 14건", index)
            self.assertIn("Rule Engine에서 해소: 12건", index)
            self.assertIn("CareON 전체에서 해소: 2건", index)
            self.assertIn("실제 생성형 답변 원문이 아니라 평가 상태 요약", index)
            self.assertIn("임상 검증 결과가 아닙니다", index)

    def test_rejects_result_and_scenario_suite_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_directory = Path(temporary_directory)
            mismatched_results = output_directory / "results.json"
            results_text = RESULTS.read_text(encoding="utf-8").replace(
                '"suite_version": "multi-pghd-v0.2-ablation"',
                '"suite_version": "different-suite"',
                1,
            )
            mismatched_results.write_text(results_text, encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "suite_version"):
                export_high_risk_gap_chats(
                    scenarios_path=SCENARIOS,
                    results_path=mismatched_results,
                    output_directory=output_directory / "export",
                )


if __name__ == "__main__":
    unittest.main()
