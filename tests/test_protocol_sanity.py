from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_protocol_documents_exist():
    assert (ROOT / "docs" / "VALIDATION_PROTOCOL.md").is_file()
    assert (ROOT / "docs" / "MODEL_REGISTER.md").is_file()


def test_all_forecast_horizons_are_documented():
    protocol = (ROOT / "docs" / "VALIDATION_PROTOCOL.md").read_text(encoding="utf-8")
    for horizon in ("5", "10", "20", "60"):
        assert horizon in protocol


def test_no_model_is_marked_as_validated_at_bootstrap():
    register = (ROOT / "docs" / "MODEL_REGISTER.md").read_text(encoding="utf-8")
    assert "non validato" in register.lower()
