from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from careon.api.contracts import (
    QuantifiedLabValue,
    SessionCreateRequest,
    SyntheticPatientProfile,
)
from careon.sessions.ablation import FeverInfectionExtraction
from careon.sessions.storage import SessionStorage


class SyntheticPatientProfileTests(unittest.TestCase):
    def test_profile_preserves_only_explicit_values_and_units(self) -> None:
        profile = SyntheticPatientProfile(
            fixture_id="PROFILE_MULTI_PGHD_001",
            age_years=54,
            eln_risk_group="adverse",
            mrd_status="positive",
            stem_cell_transplant_received=True,
            central_venous_catheter_present=True,
            neutropenia_from_cancer_therapy=True,
            latest_blood_test_date=date(2026, 7, 18),
            anc=QuantifiedLabValue(value=0.3, unit="10^9/L"),
            platelet=QuantifiedLabValue(value=42, unit="10^9/L"),
            discharge_date=date(2026, 7, 17),
            next_outpatient_date=date(2026, 7, 22),
        )

        request = SessionCreateRequest(synthetic=True, profile=profile)

        self.assertEqual("adverse", request.profile.eln_risk_group)
        self.assertTrue(request.profile.neutropenia_from_cancer_therapy)
        self.assertEqual("10^9/L", request.profile.anc.unit)
        self.assertEqual(date(2026, 7, 22), request.profile.next_outpatient_date)

    def test_profile_rejects_unitless_laboratory_values(self) -> None:
        with self.assertRaises(ValidationError):
            SessionCreateRequest(
                synthetic=True,
                profile={"anc": {"value": 0.3}},
            )

    def test_storage_round_trips_the_typed_synthetic_profile(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            storage = SessionStorage(f"sqlite:///{Path(directory) / 'careon.db'}")
            storage.initialize()
            request = SessionCreateRequest(
                synthetic=True,
                profile=SyntheticPatientProfile(
                    fixture_id="PROFILE_MULTI_PGHD_002",
                    age_years=61,
                    platelet=QuantifiedLabValue(value=55, unit="10^9/L"),
                ),
            )

            created = storage.create_session(request)
            stored = storage.read_session(created.session_id)

            self.assertIsNotNone(stored)
            assert stored is not None
            self.assertEqual(request.profile, stored.profile)
            self.assertEqual(created.created_at, stored.created_at)
            storage.close()


class PghdTimelineExtractionTests(unittest.TestCase):
    def test_extraction_preserves_explicit_onset_and_duration_text(self) -> None:
        extraction = FeverInfectionExtraction(
            diarrhea_present=True,
            symptom_onset_text="어젯밤부터",
            symptom_duration_text="약 12시간",
        )

        self.assertEqual("어젯밤부터", extraction.symptom_onset_text)
        self.assertEqual("약 12시간", extraction.symptom_duration_text)


if __name__ == "__main__":
    unittest.main()
