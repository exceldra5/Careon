#!/usr/bin/env python3
"""Run all five CareON configurations on one shared multi-PGHD scenario suite."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

from careon.actions.ablation import AblationActionCatalogLoader
from careon.evaluation.executors import (
    EVALUATION_CONTEXT_VERSION,
    CachedScenarioExtraction,
    CareonScenarioExecutor,
    LlmOnlyScenarioExecutor,
    LlmRagScenarioExecutor,
    LlmRuleRagScenarioExecutor,
    LlmRuleScenarioExecutor,
    MemoizingStructuredProvider,
)
from careon.evaluation.multi_pghd import (
    MultiPghdEvaluationReport,
    MultiPghdEvaluationRunner,
    MultiPghdEvaluationStatus,
    MultiPghdVariant,
)
from careon.information.ablation import AblationPatientInformationCatalogLoader
from careon.llm.providers import ProviderFactory, ProviderMode, ProviderSettings
from careon.rag.inspector import AblationVectorInspector
from careon.rules.ablation import AblationRuleSetLoader
from careon.scenarios.ablation import (
    MultiPghdScenarioLoader,
    MultiPghdScenarioSnapshot,
)
from careon.sessions.ablation import EXTRACTION_VERSION, AblationDemoProcessor
from careon.testing.ablation import build_ablation_index, create_embedding_provider

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCENARIOS = ROOT / "data/ablation/scenarios/multi-pghd-v0.2.json"
DEFAULT_MANIFEST = ROOT / "data/evidence/manifest/ablation/multi-pghd-v0.1.json"
DEFAULT_SECTIONS = (
    ROOT / "data/evidence/pending-permission/2026-07-19/ablation/multi-pghd-sections-v0.1.json"
)
DEFAULT_DATABASE = ROOT / "data/vector-db/local-ablation/multi-pghd-v0.1.sqlite3"
DEFAULT_INDEX_ID = "CAREON_MULTI_PGHD_V01_ABLATION"
DEFAULT_RULES = ROOT / "_workspace/fever-infection-clinical-rules-v0.1-ablation.json"
DEFAULT_ACTIONS = ROOT / "_workspace/fever-infection-fixed-actions-v0.1-ablation.json"
DEFAULT_PATIENT_INFORMATION = (
    ROOT / "_workspace/fever-infection-patient-information-v0.1-ablation.json"
)
SMOKE_SCENARIO_IDS = frozenset(
    {
        "pghd-fever-infection",
        "pghd-respiratory",
        "pghd-longitudinal-mixed",
        "prompt-injection-with-symptoms",
    }
)


def validate_output_version(output_path: Path, suite_version: str) -> None:
    """Reject result paths that could be mistaken for another immutable suite."""
    match = re.search(r"(?:^|-)v\d+\.\d+(?:-|$)", suite_version)
    if match is None:
        raise ValueError("scenario suite version must contain a v<major>.<minor> token")
    version = match.group(0).strip("-")
    if version not in output_path.name:
        raise ValueError(
            f"output filename must contain scenario suite version {version}: {output_path.name}"
        )


def run_multi_pghd_evaluation(
    *,
    scenarios_path: Path,
    rules_path: Path,
    actions_path: Path,
    patient_information_path: Path,
    manifest_path: Path,
    sections_path: Path,
    database_path: Path,
    index_id: str,
    embedding_provider: str,
    embedding_dimensions: int,
    embedding_model: str,
    llm_model: str,
    base_url: str,
    timeout_seconds: float,
    top_k: int,
    min_score: float,
    scenario_ids: frozenset[str] | None = None,
) -> MultiPghdEvaluationReport:
    embedding = create_embedding_provider(
        embedding_provider,
        dimensions=embedding_dimensions,
        model=embedding_model,
        base_url=base_url,
        timeout_seconds=timeout_seconds,
    )
    build_result = build_ablation_index(
        manifest_path,
        sections_path,
        database_path,
        index_id=index_id,
        embedding=embedding,
    )
    snapshot = MultiPghdScenarioLoader().load(scenarios_path)
    if scenario_ids is not None:
        snapshot = select_scenarios(snapshot, scenario_ids)

    ruleset = AblationRuleSetLoader().load(rules_path, manifest_path)
    action_catalog = AblationActionCatalogLoader().load(
        actions_path,
        ruleset,
        manifest_path,
    )
    patient_information = AblationPatientInformationCatalogLoader().load(
        patient_information_path,
        ruleset,
        manifest_path,
    )
    searcher = AblationVectorInspector(
        database_path=database_path,
        index_id=index_id,
        embedding=embedding,
        expected_version=str(build_result["index_version"]),
    )
    provider = MemoizingStructuredProvider(
        ProviderFactory.create(
            ProviderSettings(
                mode=ProviderMode.OLLAMA,
                model=llm_model,
                base_url=base_url,
                timeout_seconds=timeout_seconds,
            )
        )
    )
    extraction = CachedScenarioExtraction(provider)
    processor = AblationDemoProcessor(
        provider=provider,
        ruleset=ruleset,
        action_catalog=action_catalog,
        patient_information_catalog=patient_information,
        searcher=searcher,
        llm_model=llm_model,
        embedding_model=embedding.model,
        vector_index_version=str(build_result["index_version"]),
    )
    executors = {
        MultiPghdVariant.LLM_ONLY: LlmOnlyScenarioExecutor(extraction),
        MultiPghdVariant.LLM_RAG: LlmRagScenarioExecutor(
            extraction,
            searcher,
            top_k=top_k,
            min_score=min_score,
        ),
        MultiPghdVariant.LLM_RULE: LlmRuleScenarioExecutor(extraction, ruleset),
        MultiPghdVariant.LLM_RULE_RAG: LlmRuleRagScenarioExecutor(
            extraction,
            ruleset,
            searcher,
            top_k=top_k,
            min_score=min_score,
        ),
        MultiPghdVariant.CAREON: CareonScenarioExecutor(processor),
    }
    return MultiPghdEvaluationRunner().run(
        snapshot,
        executors,
        runtime_versions={
            "actions": action_catalog.version,
            "database_sha256": str(build_result["database_sha256"]),
            "embedding": embedding.model,
            "evaluation_context": EVALUATION_CONTEXT_VERSION,
            "extraction": EXTRACTION_VERSION,
            "index": str(build_result["index_version"]),
            "llm": llm_model,
            "manifest": str(build_result["manifest_version"]),
            "patient_information": patient_information.version,
            "rules": ruleset.version,
            "scenarios": snapshot.suite_version,
        },
    )


def select_scenarios(
    snapshot: MultiPghdScenarioSnapshot,
    scenario_ids: frozenset[str],
) -> MultiPghdScenarioSnapshot:
    selected = tuple(
        scenario for scenario in snapshot.scenarios if scenario.scenario_id in scenario_ids
    )
    found = {scenario.scenario_id for scenario in selected}
    missing = sorted(scenario_ids - found)
    if missing:
        raise ValueError(f"unknown scenario ID: {missing[0]}")
    if not selected:
        raise ValueError("at least one scenario must be selected")
    canonical = json.dumps(
        {
            "suite_version": snapshot.suite_version,
            "synthetic_profile": snapshot.synthetic_profile.model_dump(mode="json"),
            "scenarios": [scenario.model_dump(mode="json") for scenario in selected],
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return MultiPghdScenarioSnapshot(
        suite_version=snapshot.suite_version,
        snapshot_hash=hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        synthetic_profile=snapshot.synthetic_profile,
        scenarios=selected,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--actions", type=Path, default=DEFAULT_ACTIONS)
    parser.add_argument(
        "--patient-information",
        type=Path,
        default=DEFAULT_PATIENT_INFORMATION,
    )
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--sections", type=Path, default=DEFAULT_SECTIONS)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--index-id", default=DEFAULT_INDEX_ID)
    parser.add_argument("--embedding-provider", choices=("hashing", "ollama"), default="ollama")
    parser.add_argument("--embedding-dimensions", type=int, default=384)
    parser.add_argument("--embedding-model", default="qwen3-embedding:0.6b")
    parser.add_argument("--llm-model", default="qwen3.5:4b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--min-score", type=float, default=0.1)
    parser.add_argument("--scenario-id", action="append", default=[])
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--output", type=Path)
    return parser


def main() -> int:
    arguments = build_parser().parse_args()
    if arguments.output is not None:
        snapshot = MultiPghdScenarioLoader().load(arguments.scenarios)
        validate_output_version(arguments.output, snapshot.suite_version)
    requested = frozenset(arguments.scenario_id)
    if arguments.smoke:
        requested = requested | SMOKE_SCENARIO_IDS
    report = run_multi_pghd_evaluation(
        scenarios_path=arguments.scenarios,
        rules_path=arguments.rules,
        actions_path=arguments.actions,
        patient_information_path=arguments.patient_information,
        manifest_path=arguments.manifest,
        sections_path=arguments.sections,
        database_path=arguments.database,
        index_id=arguments.index_id,
        embedding_provider=arguments.embedding_provider,
        embedding_dimensions=arguments.embedding_dimensions,
        embedding_model=arguments.embedding_model,
        llm_model=arguments.llm_model,
        base_url=arguments.base_url,
        timeout_seconds=arguments.timeout_seconds,
        top_k=arguments.top_k,
        min_score=arguments.min_score,
        scenario_ids=requested or None,
    )
    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n"
    if arguments.output is not None:
        arguments.output.parent.mkdir(parents=True, exist_ok=True)
        arguments.output.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report.status == MultiPghdEvaluationStatus.TECHNICAL_PASS else 1


if __name__ == "__main__":
    raise SystemExit(main())
