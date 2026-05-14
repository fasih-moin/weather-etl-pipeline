"""Load transformed weather data into SQLite."""

import logging
import sqlite3

import pandas as pd

logger = logging.getLogger(__name__)

CREATE_WEATHER_READINGS_SQL = """
CREATE TABLE IF NOT EXISTS weather_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    country TEXT,
    region TEXT,
    latitude REAL,
    longitude REAL,
    timezone TEXT,
    local_time TEXT,
    temperature_c REAL,
    feels_like_c REAL,
    humidity_percent INTEGER,
    wind_speed_kmh REAL,
    wind_direction TEXT,
    pressure_mb REAL,
    visibility_km REAL,
    uv_index REAL,
    weather_description TEXT,
    is_day INTEGER,
    heat_index TEXT,
    ingested_at TEXT
);
"""


def load_to_sqlite(df: pd.DataFrame, db_path: str) -> None:
    """
    Append a DataFrame of weather readings to a SQLite database.

    Creates the database file and ``weather_readings`` table if needed,
    then appends all rows. Does not deduplicate rows (idempotent append).

    Args:
        df: Transformed weather data matching the table schema (no id).
        db_path: Path to the SQLite database file.

    Returns:
        None
    """
    if df.empty:
        logger.warning("DataFrame is empty; nothing to load")
        return

    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute(CREATE_WEATHER_READINGS_SQL)
        conn.commit()

        load_df = df.copy()

        if "local_time" in load_df.columns:
            load_df["local_time"] = pd.to_datetime(
                load_df["local_time"], errors="coerce"
            ).dt.strftime("%Y-%m-%d %H:%M:%S")

        if "ingested_at" in load_df.columns:
            load_df["ingested_at"] = pd.to_datetime(
                load_df["ingested_at"], utc=True, errors="coerce"
            ).dt.strftime("%Y-%m-%d %H:%M:%S UTC")

        if "is_day" in load_df.columns:
            load_df["is_day"] = load_df["is_day"].map(
                lambda v: 1 if v is True else (0 if v is False else None)
            )

        if "humidity_percent" in load_df.columns:
            load_df["humidity_percent"] = pd.to_numeric(
                load_df["humidity_percent"], errors="coerce"
            ).astype("Int64")

        rows_to_insert = len(load_df)
        load_df.to_sql(
            "weather_readings",
            conn,
            if_exists="append",
            index=False,
        )
        conn.commit()

        total_rows = int(
            cursor.execute(
                "SELECT COUNT(*) FROM weather_readings"
            ).fetchone()[0]
        )

        logger.info(
            "Inserted %s rows into weather_readings; table now has %s rows",
            rows_to_insert,
            total_rows,
        )
    finally:
        if conn is not None:
            conn.close()
