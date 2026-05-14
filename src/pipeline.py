"""Orchestrate extract, transform, and load for the weather ETL pipeline."""

import logging
import os
import sys
import traceback

from dotenv import load_dotenv

from src import extract, load, transform


def main() -> None:
    """
    Run the full weather ETL pipeline.

    Loads environment configuration, ensures output directories exist,
    configures logging, fetches data, transforms it, and loads into SQLite.

    Raises:
        SystemExit: With code 1 on failure; code 0 on success.
    """
    load_dotenv()

    api_key = os.environ.get("WEATHERSTACK_API_KEY")
    if not api_key or not str(api_key).strip():
        logging.error(
            "WEATHERSTACK_API_KEY is not set. Copy .env.example to .env "
            "and add your Weatherstack API key."
        )
        sys.exit(1)

    cities = [
        "Lahore",
        "Karachi",
        "Islamabad",
        "Peshawar",
        "Quetta",
        "Multan",
        "Faisalabad",
        "Rawalpindi",
        "Sialkot",
        "Hyderabad",
    ]

    db_path = "data/weather.db"

    os.makedirs("data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    log_format = "[%(asctime)s] %(levelname)s - %(message)s"
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    file_handler = logging.FileHandler("logs/pipeline.log", encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(log_format))

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(logging.Formatter(log_format))

    root_logger.addHandler(file_handler)
    root_logger.addHandler(stream_handler)

    logger = logging.getLogger(__name__)

    try:
        raw = extract.fetch_weather(cities, api_key)
        if not raw:
            logger.error("No weather data returned from extract; exiting")
            sys.exit(1)

        df = transform.transform_weather(raw)
        logger.info("Transformed DataFrame shape: %s rows, %s columns", *df.shape)

        load.load_to_sqlite(df, db_path)
        logger.info("Pipeline completed successfully")
    except Exception:
        logger.error("Pipeline failed:\n%s", traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()
