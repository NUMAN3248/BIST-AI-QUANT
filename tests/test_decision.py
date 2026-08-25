from bist_ai_quant.decision.scoring import score_symbol


def test_score_symbol_returns_bounded_scores(sample_series):
    breakdown = score_symbol(sample_series)
    assert 0.0 <= breakdown.technical_score <= 100.0
    assert 0.0 <= breakdown.ma_reaction_score <= 100.0
    assert 0.0 <= breakdown.risk_score <= 100.0
    assert 0.0 <= breakdown.overall_score <= 100.0


def test_score_symbol_suggestion_is_one_of_expected_values(sample_series):
    breakdown = score_symbol(sample_series)
    assert any(
        keyword in breakdown.suggestion for keyword in ("AL", "SAT", "BEKLE")
    )


def test_score_symbol_as_dict_serializable(sample_series):
    breakdown = score_symbol(sample_series)
    d = breakdown.as_dict()
    assert d["symbol"] == sample_series.symbol
    assert isinstance(d["reasons_positive"], list)
    assert isinstance(d["reasons_negative"], list)
