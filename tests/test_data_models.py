from datetime import date

import pytest

from bist_ai_quant.data.models import Bar, DataValidationError, Series


def test_valid_bar_passes():
    bar = Bar("ABC", date(2024, 1, 2), open=10, high=11, low=9, close=10.5, volume=1000)
    bar.validate()  # exception atmamalı


def test_high_less_than_low_raises():
    bar = Bar("ABC", date(2024, 1, 2), open=10, high=8, low=9, close=8.5, volume=1000)
    with pytest.raises(DataValidationError):
        bar.validate()


def test_negative_price_raises():
    bar = Bar("ABC", date(2024, 1, 2), open=-1, high=11, low=9, close=10, volume=1000)
    with pytest.raises(DataValidationError):
        bar.validate()


def test_close_outside_high_low_raises():
    bar = Bar("ABC", date(2024, 1, 2), open=10, high=11, low=9, close=20, volume=1000)
    with pytest.raises(DataValidationError):
        bar.validate()


def test_series_requires_ascending_dates():
    bars = [
        Bar("ABC", date(2024, 1, 3), open=10, high=11, low=9, close=10, volume=100),
        Bar("ABC", date(2024, 1, 2), open=10, high=11, low=9, close=10, volume=100),
    ]
    series = Series("ABC", bars)
    with pytest.raises(DataValidationError):
        series.validate()


def test_series_empty_raises():
    series = Series("ABC", [])
    with pytest.raises(DataValidationError):
        series.validate()


def test_series_symbol_mismatch_raises():
    bars = [Bar("XYZ", date(2024, 1, 2), open=10, high=11, low=9, close=10, volume=100)]
    series = Series("ABC", bars)
    with pytest.raises(DataValidationError):
        series.validate()
