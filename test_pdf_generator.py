import os

import pdf_generator
from pdf_generator import generate_executive_pdf


def test_generate_executive_pdf_success(tmp_path, monkeypatch):
    calls = []

    def fake_narrative(*_args, **_kwargs):
        calls.append(True)
        return ("Analisi di test offline.", "template")

    monkeypatch.setattr(
        pdf_generator,
        "generate_executive_narrative_with_source",
        fake_narrative,
    )
    sample_district = {
        "name": "Nørrebro",
        "cpi_score": 8.9,
        "rank": 1,
        "waste_supply_score": 9.5,
        "demographics_score": 8.3,
        "market_gap_score": 8.8,
        "population_gen_z": 14200,
        "avg_income_dkk": 290000
    }

    output_file = os.path.join(tmp_path, "test_report.pdf")
    generated_path = generate_executive_pdf(sample_district, filename=output_file)

    assert calls, "generate_executive_narrative_with_source (mock, no real Gemini) must be called"
    assert os.path.exists(generated_path)
    assert os.path.getsize(generated_path) > 0