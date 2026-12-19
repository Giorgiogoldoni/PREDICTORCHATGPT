from predictorchatgpt.engine import resolve_yahoo_symbol


def test_regime_universe_resolves_registry_tickers_to_price_symbols():
    assert resolve_yahoo_symbol("MWEQ", "Borsa Italiana (ticker MWEQ.MI)") == "MWEQ.MI"
    assert resolve_yahoo_symbol("QDVA", "Xetra (ticker QDVA.DE)") == "QDVA.DE"
    assert resolve_yahoo_symbol("MCEU", "Euronext Paris (ticker MCEU.PA)") == "MCEU.PA"
    assert resolve_yahoo_symbol("IWMO.MI", "Borsa Italiana") == "IWMO.MI"
    assert resolve_yahoo_symbol("UNKNOWN", "Unlisted venue") is None
