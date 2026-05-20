"""
pytest fixtures, shared across all test layers.
共用 fixture: 測試用的地點、client、schema。
"""
from __future__ import annotations

import sys
from pathlib import Path

# 確保 src/ 可以被 import / make src/ importable
ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

import pytest
from src.open_meteo_client import OpenMeteoClient


# Taipei, Tokyo, Berlin — 跨時區 / cross-timezone sanity checks
LOCATIONS = {
    "taipei": (25.0330, 121.5654),
    "tokyo": (35.6762, 139.6503),
    "berlin": (52.5200, 13.4050),
}


@pytest.fixture(scope="session")
def locations() -> dict[str, tuple[float, float]]:
    return LOCATIONS


@pytest.fixture(scope="session")
def client():
    """共用一個 httpx client, session 結束才關。"""
    c = OpenMeteoClient(timeout=15.0)
    yield c
    c.close()


@pytest.fixture(scope="session")
def forecast_schema() -> dict:
    """
    Open-Meteo forecast 回應的最小 JSON schema。
    Minimal JSON schema for the forecast response.
    """
    return {
        "type": "object",
        "required": ["latitude", "longitude", "timezone", "hourly"],
        "properties": {
            "latitude": {"type": "number"},
            "longitude": {"type": "number"},
            "timezone": {"type": "string"},
            "elevation": {"type": "number"},
            "hourly": {
                "type": "object",
                "required": ["time", "temperature_2m"],
                "properties": {
                    "time": {"type": "array", "items": {"type": "string"}},
                    "temperature_2m": {
                        "type": "array",
                        "items": {"type": ["number", "null"]},
                    },
                },
            },
        },
    }


@pytest.fixture(scope="session")
def archive_schema() -> dict:
    return {
        "type": "object",
        "required": ["latitude", "longitude", "daily"],
        "properties": {
            "latitude": {"type": "number"},
            "longitude": {"type": "number"},
            "daily": {
                "type": "object",
                "required": ["time"],
                "properties": {
                    "time": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
    }
