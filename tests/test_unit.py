"""
Unit tests — pure functions only, no network.
單元測試: 只測純函式, 不發 HTTP 請求, 在離線環境也能跑。
"""
from __future__ import annotations

import pytest

from src.open_meteo_client import (
    average_temperature,
    build_archive_params,
    build_forecast_params,
    validate_coordinates,
    validate_hourly_vars,
)

pytestmark = pytest.mark.unit


class TestValidateCoordinates:
    def test_accepts_valid_taipei(self):
        validate_coordinates(25.033, 121.5654)

    def test_accepts_extremes(self):
        validate_coordinates(90, 180)
        validate_coordinates(-90, -180)

    @pytest.mark.parametrize(
        "lat,lon",
        [
            (91, 0),
            (-91, 0),
            (0, 181),
            (0, -181),
            (200, 200),
        ],
    )
    def test_rejects_out_of_range(self, lat, lon):
        with pytest.raises(ValueError):
            validate_coordinates(lat, lon)


class TestValidateHourlyVars:
    def test_accepts_known_variables(self):
        validate_hourly_vars(["temperature_2m", "precipitation"])

    def test_rejects_empty_list(self):
        with pytest.raises(ValueError):
            validate_hourly_vars([])

    def test_rejects_unknown_variable(self):
        with pytest.raises(ValueError) as exc:
            validate_hourly_vars(["temperature_2m", "made_up_variable"])
        assert "made_up_variable" in str(exc.value)


class TestBuildForecastParams:
    def test_minimal_params(self):
        p = build_forecast_params(25.0, 121.5)
        assert p["latitude"] == 25.0
        assert p["longitude"] == 121.5
        assert p["forecast_days"] == 7
        assert p["timezone"] == "auto"
        assert "hourly" not in p

    def test_with_hourly(self):
        p = build_forecast_params(
            25.0, 121.5, hourly=["temperature_2m", "precipitation"]
        )
        # 逗號串連而不是 list, 因為 query string 要這樣
        # comma-joined, that is what the API wants in the query string
        assert p["hourly"] == "temperature_2m,precipitation"

    def test_rejects_zero_forecast_days(self):
        with pytest.raises(ValueError):
            build_forecast_params(25.0, 121.5, forecast_days=0)

    def test_rejects_too_many_forecast_days(self):
        with pytest.raises(ValueError):
            build_forecast_params(25.0, 121.5, forecast_days=20)


class TestBuildArchiveParams:
    def test_basic(self):
        p = build_archive_params(
            25.0, 121.5, "2024-01-01", "2024-01-31", daily=["temperature_2m_max"]
        )
        assert p["start_date"] == "2024-01-01"
        assert p["end_date"] == "2024-01-31"
        assert p["daily"] == "temperature_2m_max"

    @pytest.mark.parametrize(
        "bad_date",
        ["2024/01/01", "01-01-2024", "2024-1-1", "not-a-date"],
    )
    def test_rejects_bad_date_format(self, bad_date):
        with pytest.raises(ValueError):
            build_archive_params(25.0, 121.5, bad_date, "2024-01-31")


class TestAverageTemperature:
    def test_basic_average(self):
        block = {"temperature_2m": [10.0, 20.0, 30.0]}
        assert average_temperature(block) == 20.0

    def test_handles_negative(self):
        block = {"temperature_2m": [-5.0, 5.0]}
        assert average_temperature(block) == 0.0

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            average_temperature({"temperature_2m": []})

    def test_missing_key_raises(self):
        with pytest.raises(ValueError):
            average_temperature({})
