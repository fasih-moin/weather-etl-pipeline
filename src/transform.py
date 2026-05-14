"""Transform raw Weatherstack responses into a clean tabular dataset."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def _safe_float(value: Any) -> Any:
    """Convert value to float if possible, else return None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value: Any) -> Any:
    """Convert value to int if possible, else return None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _parse_is_day(value: Any) -> Any:
    """Map API is_day string to boolean."""
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text == "yes":
        return True
    if text == "no":
        return False
    return None


def transform_weather(raw_data: list) -> pd.DataFrame:
    """
    Transform a list of raw Weatherstack API dicts into a pandas DataFrame.

    Applies field extraction, type coercion, rounding, null filtering,
    datetime parsing, and heat index labelling.

    Args:
        raw_data: List of raw API response dictionaries.

    Returns:
        Cleaned pandas DataFrame ready for loading into SQLite.
    """
    rows: List[Dict[str, Any]] = []

    for item in raw_data:
        if not isinstance(item, dict):
            logger.warning("Skipping non-dict raw record")
            continue

        location = item.get("location") or {}
        current = item.get("current") or {}

        descriptions = current.get("weather_descriptions") or []
        if isinstance(descriptions, list) and descriptions:
            weather_description = descriptions[0]
        else:
            weather_description = None

        row = {
            "city": location.get("name"),
            "country": location.get("country"),
            "region": location.get("region"),
            "latitude": _safe_float(location.get("lat")),
            "longitude": _safe_float(location.get("lon")),
            "timezone": location.get("timezone_id"),
            "local_time": location.get("localtime"),
            "temperature_c": _safe_float(current.get("temperature")),
            "feels_like_c": _safe_float(current.get("feelslike")),
            "humidity_percent": _safe_int(current.get("humidity")),
            "wind_speed_kmh": _safe_float(current.get("wind_speed")),
            "wind_direction": current.get("wind_dir"),
            "pressure_mb": _safe_float(current.get("pressure")),
            "visibility_km": _safe_float(current.get("visibility")),
            "uv_index": _safe_float(current.get("uv_index")),
            "weather_description": weather_description,
            "is_day": _parse_is_day(current.get("is_day")),
            "ingested_at": datetime.now(timezone.utc),
        }
        rows.append(row)

    df = pd.DataFrame(rows)

    if df.empty:
        logger.info("No rows built from raw data; returning empty DataFrame")
        return df

    df = df.dropna(subset=["city", "temperature_c"], how="any")

    if df.empty:
        logger.info("All rows dropped due to null city or temperature")
        return df

    df["local_time"] = pd.to_datetime(df["local_time"], errors="coerce")

    df["temperature_c"] = df["temperature_c"].round(1)
    df["feels_like_c"] = df["feels_like_c"].round(1)

    df["humidity_percent"] = pd.to_numeric(
        df["humidity_percent"], errors="coerce"
    ).astype("Int64")

    humidity_numeric = df["humidity_percent"].astype("float")
    high_heat_mask = (df["temperature_c"] > 27) & (humidity_numeric > 40)
    df["heat_index"] = np.where(high_heat_mask, "High", "Normal")

    return df.reset_index(drop=True)
