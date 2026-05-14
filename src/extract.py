"""Extract weather data from the Weatherstack API."""

import logging
from typing import Any, Dict, List

import requests

logger = logging.getLogger(__name__)

WEATHERSTACK_CURRENT_URL = "http://api.weatherstack.com/current"


def _redact_secret(message: str, secret: str) -> str:
    """Replace a secret substring so logs never leak credentials."""
    if not secret:
        return message
    return message.replace(secret, "***REDACTED***")


def fetch_weather(cities: list, api_key: str) -> list:
    """
    Fetch current weather for each city from the Weatherstack API.

    Requests are made sequentially. Failures for individual cities are
    logged and skipped; the function always returns (possibly empty) results.

    Args:
        cities: List of city names to query.
        api_key: Weatherstack API access key.

    Returns:
        List of raw JSON response dictionaries (one per successful fetch).
    """
    results: List[Dict[str, Any]] = []

    for city in cities:
        params = {"access_key": api_key, "query": city}
        try:
            logger.info("Fetching weather for city: %s", city)
            response = requests.get(
                WEATHERSTACK_CURRENT_URL,
                params=params,
                timeout=30,
            )
        except requests.RequestException as exc:
            safe_detail = _redact_secret(str(exc), api_key)
            logger.warning(
                "Network error fetching weather for %s: %s", city, safe_detail
            )
            continue

        if response.status_code != 200:
            logger.warning(
                "Bad status code %s for city %s: %s",
                response.status_code,
                city,
                response.text[:500],
            )
            continue

        try:
            payload = response.json()
        except ValueError as exc:
            logger.warning("Invalid JSON for city %s: %s", city, exc)
            continue

        if payload.get("success") is False:
            error_info = payload.get("error", {})
            logger.warning(
                "API reported failure for city %s: %s",
                city,
                error_info,
            )
            continue

        if not isinstance(payload, dict):
            logger.warning("Unexpected response type for city %s", city)
            continue

        location = payload.get("location")
        current = payload.get("current")
        if not isinstance(location, dict) or not isinstance(current, dict):
            logger.warning("Missing location or current data for city %s", city)
            continue

        logger.info("Successfully fetched weather for city: %s", city)
        results.append(payload)

    return results
