"""
Integration tests — simulate a real user workflow that chains several
endpoints together. Open-Meteo is read-only so the "user flow" is:
查現況 -> 抓預報 -> 抓歷史同期 -> 比較今年 vs 歷年。

If any step fails the whole flow fails, just like a real product flow.
"""
from __future__ import annotations

import statistics
from datetime import date, timedelta

import pytest

from src.open_meteo_client import average_temperature

pytestmark = pytest.mark.integration


class TestWeatherUserFlow:
    """
    使用者故事 / User story:
    一位住台北的使用者, 想知道明天會不會比過去 5 年的同期還熱。
    A Taipei user wants to know if tomorrow will be warmer than the same
    week over the last 5 years.
    """

    def test_full_flow_taipei(self, client, locations):
        lat, lon = locations["taipei"]

        # Step 1: 抓未來 2 天的 hourly 預報
        # Step 1: pull 2-day hourly forecast
        forecast = client.get_forecast(
            latitude=lat,
            longitude=lon,
            hourly=["temperature_2m"],
            forecast_days=2,
        )
        assert "hourly" in forecast
        forecast_avg = average_temperature(forecast["hourly"])

        # Step 2: 抓去年同一週的歷史資料當基準
        # Step 2: grab last year's same week as a baseline
        today = date.today()
        last_year_start = (today - timedelta(days=365)).isoformat()
        last_year_end = (today - timedelta(days=358)).isoformat()
        archive = client.get_archive(
            latitude=lat,
            longitude=lon,
            start_date=last_year_start,
            end_date=last_year_end,
            daily=["temperature_2m_max", "temperature_2m_min"],
        )
        assert "daily" in archive
        maxes = archive["daily"]["temperature_2m_max"]
        mins = archive["daily"]["temperature_2m_min"]
        # 過濾掉 None, archive 偶爾會有缺值
        # filter out None, archive sometimes has gaps
        clean = [(mx + mn) / 2 for mx, mn in zip(maxes, mins) if mx and mn]
        assert clean, "no clean archive data, cannot compare"
        baseline = statistics.mean(clean)

        # Step 3: 確認兩個數字都在合理範圍 (台北一年內不會超過 50 度也不會低於 -10)
        # Step 3: sanity-check both numbers stay in a plausible band for Taipei
        assert -10 < forecast_avg < 50, f"forecast_avg looks weird: {forecast_avg}"
        assert -10 < baseline < 50, f"baseline looks weird: {baseline}"

        # Step 4: 算差值, 不對輸出做斷言, 只確認流程跑得完
        # Step 4: compute the diff, no assertion on direction, just that we got here
        diff = forecast_avg - baseline
        print(f"\nforecast_avg={forecast_avg:.2f}  baseline={baseline:.2f}  diff={diff:+.2f}")


class TestMultiCityComparison:
    """
    比較三個城市同一時段的平均溫, 確認都能成功回傳資料且數字合理。
    Pull the same hourly forecast for three cities and compare.
    """

    def test_three_cities_all_return_data(self, client, locations):
        results: dict[str, float] = {}
        for name, (lat, lon) in locations.items():
            data = client.get_forecast(
                latitude=lat,
                longitude=lon,
                hourly=["temperature_2m"],
                forecast_days=1,
            )
            assert data["hourly"]["temperature_2m"], f"{name} has no temperature data"
            results[name] = average_temperature(data["hourly"])

        # 三個城市應該都拿到數字
        assert set(results) == set(locations)
        # 柏林一般比台北冷, 但不寫死斷言, 只記錄
        # Berlin is usually colder than Taipei but we will not hard-assert,
        # just print so a human can sanity-check the run.
        print("\nCity averages:", results)


class TestErrorRecovery:
    """
    錯誤處理: 故意送壞請求, 確認 client 會丟 HTTPStatusError 而不是吞掉。
    Bad request on purpose, the client should raise instead of swallowing.
    """

    def test_invalid_latitude_raises(self, client):
        import httpx

        with pytest.raises((ValueError, httpx.HTTPStatusError)):
            client.get_forecast(latitude=999, longitude=121.5, hourly=["temperature_2m"])

    def test_invalid_date_range_raises(self, client, locations):
        import httpx

        lat, lon = locations["taipei"]
        # end_date 在 start_date 之前, API 應該回 400
        with pytest.raises((ValueError, httpx.HTTPStatusError)):
            client.get_archive(
                latitude=lat,
                longitude=lon,
                start_date="2024-12-31",
                end_date="2024-01-01",
                daily=["temperature_2m_max"],
            )
