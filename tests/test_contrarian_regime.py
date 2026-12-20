from predictorchatgpt.contrarian_regime import (
    MODEL,
    MODEL_VERSION,
    HORIZONS,
    contrarian_agreement_state,
)


def test_contrarian_agreement_reverses_only_matching_non_neutral_states():
    assert contrarian_agreement_state(1, 1) == -1
    assert contrarian_agreement_state(-1, -1) == 1
    assert contrarian_agreement_state(1, -1) == 0
    assert contrarian_agreement_state(-1, 1) == 0
    assert contrarian_agreement_state(0, 1) == 0
    assert contrarian_agreement_state(1, 0) == 0
    assert contrarian_agreement_state(0, 0) == 0


def test_contrarian_model_has_distinct_frozen_identity():
    assert MODEL == "kama_ha_contrarian_agreement"
    assert len(MODEL_VERSION) == 64


def test_contrarian_ledger_uses_five_sessions_as_primary_horizon():
    assert HORIZONS == (5, 10, 20)
