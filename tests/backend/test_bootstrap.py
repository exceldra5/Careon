from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from careon.config import AppSettings, RuntimeEnvironment
from careon.health import HealthStatus, build_health_status


class AppSettingsTests(unittest.TestCase):
    def test_defaults_are_local_and_fail_closed(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            settings = AppSettings.from_environment()

        self.assertEqual(RuntimeEnvironment.LOCAL, settings.environment)
        self.assertEqual("sqlite:///./careon.db", settings.database_url)
        self.assertFalse(settings.external_llm_enabled)
        self.assertFalse(settings.ablation_inspector_enabled)
        self.assertFalse(settings.ablation_demo_enabled)
        self.assertEqual("configuration_blocked", settings.clinical_readiness)

    def test_ablation_inspector_requires_explicit_local_configuration(self) -> None:
        with patch.dict(
            os.environ,
            {
                "CAREON_ABLATION_INSPECTOR_ENABLED": "true",
                "CAREON_ABLATION_EMBEDDING_PROVIDER": "ollama",
                "CAREON_ABLATION_EMBEDDING_DIMENSIONS": "384",
            },
            clear=True,
        ):
            settings = AppSettings.from_environment()

        self.assertTrue(settings.ablation_inspector_enabled)
        self.assertEqual("ollama", settings.ablation_embedding_provider)
        self.assertEqual(384, settings.ablation_embedding_dimensions)
        self.assertEqual("configuration_blocked", settings.clinical_readiness)

    def test_ablation_demo_uses_explicit_local_ollama_configuration(self) -> None:
        with patch.dict(
            os.environ,
            {
                "CAREON_ABLATION_DEMO_ENABLED": "true",
                "CAREON_ABLATION_LLM_MODEL": "qwen3.5:4b",
                "CAREON_ABLATION_LLM_BASE_URL": "http://127.0.0.1:11434",
            },
            clear=True,
        ):
            settings = AppSettings.from_environment()

        self.assertTrue(settings.ablation_demo_enabled)
        self.assertEqual("qwen3.5:4b", settings.ablation_llm_model)
        self.assertEqual("http://127.0.0.1:11434", settings.ablation_llm_base_url)
        self.assertEqual("configuration_blocked", settings.clinical_readiness)

    def test_invalid_boolean_environment_value_is_rejected(self) -> None:
        with (
            patch.dict(
                os.environ,
                {"CAREON_EXTERNAL_LLM_ENABLED": "sometimes"},
                clear=True,
            ),
            self.assertRaisesRegex(ValueError, "CAREON_EXTERNAL_LLM_ENABLED"),
        ):
            AppSettings.from_environment()

    def test_repr_does_not_expose_api_key(self) -> None:
        with patch.dict(
            os.environ,
            {"CAREON_EXTERNAL_LLM_API_KEY": "synthetic-secret-for-test"},
            clear=True,
        ):
            settings = AppSettings.from_environment()

        self.assertNotIn("synthetic-secret-for-test", repr(settings))


class HealthStatusTests(unittest.TestCase):
    def test_health_status_separates_process_health_from_clinical_readiness(self) -> None:
        status = build_health_status(version="0.1.0")

        self.assertEqual(
            HealthStatus(
                service="careon-backend",
                version="0.1.0",
                process_status="ok",
                clinical_readiness="configuration_blocked",
                conversation_policy="finite-rule-pruning-v0.1",
                process_started_at=status.process_started_at,
            ),
            status,
        )
        self.assertTrue(status.process_started_at.endswith("+00:00"))


if __name__ == "__main__":
    unittest.main()
