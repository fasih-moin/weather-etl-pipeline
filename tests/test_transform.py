"""Unit tests for transform.transform_weather."""

import pandas as pd
import pytest

from src.transform import transform_weather


def _base_payload(
    city: str,
    temperature: float | None,
    humidity: int,
    **overrides,
):
    """Build a minimal Weatherstack-style response dict."""
    current = {
        "temperature": temperature,
        "feelslike": temperature,
        "humidity": humidity,
        "wind_speed": 10,
        "wind_dir": "N",
        "pressure": 1000,
        "visibility": 10,
        "uv_index": 5,
        "weather_descriptions": ["Clear"],
        "is_day": "yes",
    }
    location = {
        "name": city,
        "country": "Pakistan",
        "region": "Test",
        "lat": 31.5,
        "lon": 74.3,
        "timezone_id": "Asia/Karachi",
        "localtime": "2024-01-15 12:00",
    }
    payload = {"location": location, "current": current}
    payload.update(overrides)
    return payload


def test_transform_returns_dataframe():
    """transform_weather should return a pandas DataFrame."""
    raw_data = [
        _base_payload("Lahore", 25.0, 30),
        _base_payload("Karachi", 28.0, 35),
    ]
    result = transform_weather(raw_data)
    assert isinstance(result, pd.DataFrame)


def test_transform_correct_columns():
    """Output DataFrame should contain all expected columns."""
    raw_data = [
        _base_payload("Lahore", 25.0, 30),
        _base_payload("Karachi", 28.0, 35),
    ]
    result = transform_weather(raw_data)
    expected = {
        "city",
        "country",
        "region",
        "latitude",
        "longitude",
        "timezone",
        "local_time",
        "temperature_c",
        "feels_like_c",
        "humidity_percent",
        "wind_speed_kmh",
        "wind_direction",
        "pressure_mb",
        "visibility_km",
        "uv_index",
        "weather_description",
        "is_day",
        "ingested_at",
        "heat_index",
    }
    assert expected.issubset(set(result.columns))


def test_heat_index_logic():
    """Rows with temp > 27 and humidity > 40 should be marked High."""
    raw_data = [
        _base_payload("HotCity", 30.0, 50),
    ]
    result = transform_weather(raw_data)
    assert len(result) == 1
    assert result.iloc[0]["heat_index"] == "High"


def test_drops_null_temperature():
    """Rows missing temperature should be removed."""
    good = _base_payload("Lahore", 22.0, 40)
    bad = _base_payload("Nowhere", None, 40)  # type: ignore[arg-type]
    raw_data = [good, bad]
    result = transform_weather(raw_data)
    assert len(result) == 1
    assert result.iloc[0]["city"] == "Lahore"


def test_transform_weatherstack_sample_json_shape():
    """
    Realistic Weatherstack /current payload (string lat/lon, nested objects).

    Mirrors the structure returned by the live API for portfolio regression
    coverage.
    """
    raw_data = [
        {
            "request": {
                "type": "City",
                "query": "New York, United States of America",
                "language": "en",
                "unit": "m",
            },
            "location": {
                "name": "New York",
                "country": "United States of America",
                "region": "New York",
                "lat": "40.714",
                "lon": "-74.006",
                "timezone_id": "America/New_York",
                "localtime": "2024-05-14 09:32",
                "localtime_epoch": 1715679120,
                "utc_offset": "-4.0",
            },
            "current": {
                "observation_time": "01:32 PM",
                "temperature": 18,
                "weather_code": 116,
                "weather_icons": ["https://weatherstack.com"],
                "weather_descriptions": ["Partly cloudy"],
                "wind_speed": 11,
                "wind_degree": 120,
                "wind_dir": "ESE",
                "pressure": 1012,
                "precip": 0,
                "humidity": 55,
                "cloudcover": 25,
                "feelslike": 18,
                "uv_index": 5,
                "visibility": 16,
                "is_day": "yes",
            },
        }
    ]
    result = transform_weather(raw_data)
    assert len(result) == 1
    row = result.iloc[0]
    assert row["city"] == "New York"
    assert row["country"] == "United States of America"
    assert row["region"] == "New York"
    assert row["latitude"] == pytest.approx(40.714)
    assert row["longitude"] == pytest.approx(-74.006)
    assert row["timezone"] == "America/New_York"
    assert row["temperature_c"] == 18.0
    assert row["feels_like_c"] == 18.0
    assert int(row["humidity_percent"]) == 55
    assert row["wind_speed_kmh"] == 11.0
    assert row["wind_direction"] == "ESE"
    assert row["pressure_mb"] == 1012.0
    assert row["visibility_km"] == 16.0
    assert row["uv_index"] == 5.0
    assert row["weather_description"] == "Partly cloudy"
    assert bool(row["is_day"]) is True
    assert row["heat_index"] == "Normal"
