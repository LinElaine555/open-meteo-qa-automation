"""
Open-Meteo API client wrapper.
封裝 Open-Meteo 的 forecast / archive 兩個 endpoint，
把 URL 組裝、參數驗證、回應解析拆成獨立函式，方便做 unit test。

This is a thin wrapper so the unit tests can exercise pure functions
(no network), and the api tests can exercise real HTTP calls.
"""
from __future__ import annotations

import httpx
from typing import Any

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# 合法的 hourly 變數白名單 (節錄, 完整清單見 https://open-meteo.com/en/docs)
# Allowed hourly variables, partial list from Open-Meteo docs.
ALLOWED_HOURLY_VARS = {
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
    "pressure_msl",
    "apparent_temperature",
}

ALLOWED_DAILY_VARS = {
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "wind_speed_10m_max",
    "sunrise",
    "sunset",
}


def validate_coordinates(latitude: float, longitude: float) -> None:
    """檢查經緯度是否在合法範圍 / Reject coordinates outside the valid range."""
    if not -90 <= latitude <= 90:
        raise ValueError(f"latitude must be in [-90, 90], got {latitude}")
    if not -180 <= longitude <= 180:
        raise ValueError(f"longitude must be in [-180, 180], got {longitude}")


def validate_hourly_vars(variables: list[str]) -> None:
    """檢查 hourly 變數是否在白名單內 / Make sure each variable is supported."""
    if not variables:
        raise ValueError("hourly variables list cannot be empty")
    bad = [v for v in variables if v not in ALLOWED_HOURLY_VARS]
    if bad:
        raise ValueError(f"unknown hourly variables: {bad}")


def build_forecast_params(
    latitude: float,
    longitude: float,
    hourly: list[str] | None = None,
    daily: list[str] | None = None,
    forecast_days: int = 7,
    timezone: str = "auto",
) -> dict[str, Any]:
    """
    組裝 forecast endpoint 的 query string。
    Pure function, easy to unit test.
    """
    validate_coordinates(latitude, longitude)
    if not 1 <= forecast_days <= 16:
        raise ValueError(f"forecast_days must be in [1, 16], got {forecast_days}")

    params: dict[str, Any] = {
        "latitude": latitude,
        "longitude": longitude,
        "forecast_days": forecast_days,
        "timezone": timezone,
    }
    if hourly:
        validate_hourly_vars(hourly)
        params["hourly"] = ",".join(hourly)
    if daily:
        params["daily"] = ",".join(daily)
    return params


def build_archive_params(
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    daily: list[str] | None = None,
) -> dict[str, Any]:
    """
    組裝 archive (歷史氣象) endpoint 的 query string。
    日期格式必須是 YYYY-MM-DD。
    """
    validate_coordinates(latitude, longitude)
    # 粗略檢查日期格式, 真實格式驗證交給 API 端。
    # Loose date-format sanity check; the API does the real validation.
    for label, value in (("start_date", start_date), ("end_date", end_date)):
        if len(value) != 10 or value[4] != "-" or value[7] != "-":
            raise ValueError(f"{label} must look like YYYY-MM-DD, got {value!r}")

    params: dict[str, Any] = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
    }
    if daily:
        params["daily"] = ",".join(daily)
    return params


class OpenMeteoClient:
    """
    薄薄一層 client, 真實 HTTP 呼叫都在這裡發生。
    Thin client wrapper, all real HTTP happens here.
    """

    def __init__(self, timeout: float = 10.0) -> None:
        self._client = httpx.Client(timeout=timeout)

    def __enter__(self) -> "OpenMeteoClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self._client.close()

    def close(self) -> None:
        self._client.close()

    def get_forecast(self, **kwargs: Any) -> dict[str, Any]:
        params = build_forecast_params(**kwargs)
        resp = self._client.get(FORECAST_URL, params=params)
        resp.raise_for_status()
        return resp.json()

    def get_archive(self, **kwargs: Any) -> dict[str, Any]:
        params = build_archive_params(**kwargs)
        resp = self._client.get(ARCHIVE_URL, params=params)
        resp.raise_for_status()
        return resp.json()


def average_temperature(hourly_block: dict[str, Any]) -> float:
    """
    從 hourly 區塊取出 temperature_2m 算平均。
    Pull temperature_2m from an hourly block and return the mean.
    """
    temps = hourly_block.get("temperature_2m") or []
    if not temps:
        raise ValueError("hourly block has no temperature_2m data")
    return sum(temps) / len(temps)
