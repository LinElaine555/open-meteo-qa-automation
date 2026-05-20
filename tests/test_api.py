"""
API tests — real HTTP calls to Open-Meteo. Validate status code, schema,
required fields, boundary parameters, and error handling.
API 層測試: 真的打 Open-Meteo, 驗 status code、schema、欄位、邊界。
"""
from __future__ import annotations

import httpx
import pytest
from jsonschema import validate

from src.open_meteo_client import FORECAST_URL, ARCHIVE_URL, build_forecast_params

pytestmark = pytest.mark.api


class TestForecastStatusCode:
    def test_returns_200_for_valid_request(self, client, locations):
        lat, lon = locations["taipei"]
        data = client.get_forecast(latitude=lat, longitude=lon, hourly=["temperature_2m"])
        assert "hourly" in data

    def test_returns_400_for_missing_latitude(self):
        # 故意打壞請求, 應該收到 400
        # malformed request on purpose, should get 400
        resp = httpx.get(FORECAST_URL, params={"longitude": 121.5}, timeout=10.0)
        assert resp.status_code == 400

    def test_returns_400_for_out_of_range_lat(self):
        resp = httpx.get(
            FORECAST_URL,
            params={"latitude": 999, "longitude": 121.5},
            timeout=10.0,
        )
        assert resp.status_code == 400


class TestForecastResponseSchema:
    def test_response_matches_schema(self, client, locations, forecast_schema):
        lat, lon = locations["taipei"]
        data = client.get_forecast(
            latitude=lat, longitude=lon, hourly=["temperature_2m"], forecast_days=3
        )
        validate(instance=data, schema=forecast_schema)

    def test_returns_requested_variables(self, client, locations):
        lat, lon = locations["tokyo"]
        data = client.get_forecast(
            latitude=lat,
            longitude=lon,
            hourly=["temperature_2m", "precipitation", "wind_speed_10m"],
            forecast_days=2,
        )
        hourly = data["hourly"]
        for var in ["time", "temperature_2m", "precipitation", "wind_speed_10m"]:
            assert var in hourly, f"missing {var} in hourly block"

    def test_time_and_temperature_have_same_length(self, client, locations):
        lat, lon = locations["berlin"]
        data = client.get_forecast(
            latitude=lat, longitude=lon, hourly=["temperature_2m"], forecast_days=2
        )
        hourly = data["hourly"]
        assert len(hourly["time"]) == len(hourly["temperature_2m"])

    def test_forecast_days_controls_length(self, client, locations):
        lat, lon = locations["taipei"]
        data = client.get_forecast(
            latitude=lat, longitude=lon, hourly=["temperature_2m"], forecast_days=1
        )
        # 1 天的 hourly 大約 24 筆 (依時區可能 23–25)
        # one day of hourly data should be roughly 24 entries (23-25 with DST)
        assert 22 <= len(data["hourly"]["time"]) <= 26


class TestForecastParameterCombinations:
    @pytest.mark.parametrize("city", ["taipei", "tokyo", "berlin"])
    def test_works_across_timezones(self, client, locations, city):
        lat, lon = locations[city]
        data = client.get_forecast(
            latitude=lat, longitude=lon, hourly=["temperature_2m"], forecast_days=1
        )
        # timezone 是 "auto" 時 API 會自動填入該地時區
        # with timezone=auto the API fills in the local zone
        assert data["timezone"] != "GMT"

    def test_daily_variables_returned(self, client, locations):
        lat, lon = locations["taipei"]
        data = client.get_forecast(
            latitude=lat,
            longitude=lon,
            daily=["temperature_2m_max", "temperature_2m_min"],
            forecast_days=3,
        )
        assert "daily" in data
        assert len(data["daily"]["time"]) == 3


class TestArchiveEndpoint:
    def test_archive_returns_200(self, client, locations):
        lat, lon = locations["taipei"]
        data = client.get_archive(
            latitude=lat,
            longitude=lon,
            start_date="2024-01-01",
            end_date="2024-01-07",
            daily=["temperature_2m_max", "temperature_2m_min"],
        )
        assert "daily" in data

    def test_archive_schema(self, client, locations, archive_schema):
        lat, lon = locations["berlin"]
        data = client.get_archive(
            latitude=lat,
            longitude=lon,
            start_date="2024-06-01",
            end_date="2024-06-30",
            daily=["temperature_2m_max"],
        )
        validate(instance=data, schema=archive_schema)
        assert len(data["daily"]["time"]) == 30
