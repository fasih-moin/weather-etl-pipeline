# Weather ETL Pipeline

Automated ETL pipeline that ingests live weather for ten Pakistani cities from the Weatherstack API, cleans the data with pandas, and appends readings to a SQLite database on a schedule.

## Architecture

```
+----------------+     +----------+     +------------+     +------+     +----------+
| Weatherstack   | --> | Extract  | --> | Transform  | --> | Load | --> | SQLite   |
| API (HTTP)     |     | (requests)     | (pandas)   |     |      |     | weather  |
+----------------+     +----------+     +------------+     +------+     | readings |
                                                                          +----------+
```

## Tech Stack

- Python 3.11+ (Dockerfile and CI use 3.11; `pandas` is pinned for 3.11–3.13 wheels on Windows)
- `requests` for HTTP calls to the Weatherstack API
- `pandas` for transformation and cleaning
- SQLite via the standard library `sqlite3` module
- Docker and Docker Compose for containerised runs
- GitHub Actions for CI/CD and daily scheduling
- `python-dotenv` for local environment configuration
- Built-in `logging` for structured logs (console and file)

## Project Structure

```
weather-etl-pipeline/
├── .github/
│   └── workflows/
│       └── etl.yml
├── src/
│   ├── __init__.py
│   ├── extract.py
│   ├── transform.py
│   ├── load.py
│   └── pipeline.py
├── data/
│   └── weather.db        # created at runtime (git ignored)
├── logs/
│   └── pipeline.log      # created at runtime (git ignored)
├── tests/
│   └── test_transform.py
├── pytest.ini
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Setup

1. **Clone the repository**

   ```bash
   git clone <your-repo-url>
   cd weather-etl-pipeline
   ```

2. **Configure environment variables**

   Copy the example env file and add your Weatherstack API key:

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and set `WEATHERSTACK_API_KEY` to your key from [Weatherstack](https://weatherstack.com/).

   **Optional — virtual environment:** create `.venv` in the project root, then activate it before installing packages.

   - **PowerShell (Windows):** `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1`  
     Use **`.venv`** in the path (with the leading dot), not `venv`. If activation is blocked by policy, run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
   - **bash/zsh:** `python -m venv .venv` then `source .venv/bin/activate`

   PowerShell does not support the `source` command (that is a Unix shell builtin).

3. **Install Python dependencies** (Python **3.11**, **3.12**, or **3.13**; use a venv if your system Python is older)

   ```bash
   pip install -r requirements.txt
   ```

   If `pandas` tries to compile from source on Windows, you are likely on an unsupported Python version for the pinned wheel set—install **Python 3.11+** from [python.org](https://www.python.org/downloads/) or run via **Docker** instead.

   To run unit tests locally, install `pytest` (the GitHub Actions workflow installs this automatically):

   ```bash
   pip install pytest==8.3.4
   pytest
   ```

4. **Run locally**

   ```bash
   python -m src.pipeline
   ```

5. **Run with Docker**

   ```bash
   docker-compose up --build
   ```

   Ensure `.env` exists in the project root so Compose can inject credentials.

## Database Schema

Table: `weather_readings`

| Column                 | Type    | Notes                    |
|------------------------|---------|--------------------------|
| `id`                   | INTEGER | Primary key, autoincrement |
| `city`                 | TEXT    | Not null                 |
| `country`              | TEXT    |                          |
| `region`               | TEXT    |                          |
| `latitude`             | REAL    |                          |
| `longitude`            | REAL    |                          |
| `timezone`             | TEXT    |                          |
| `local_time`           | TEXT    |                          |
| `temperature_c`        | REAL    |                          |
| `feels_like_c`         | REAL    |                          |
| `humidity_percent`     | INTEGER |                          |
| `wind_speed_kmh`       | REAL    |                          |
| `wind_direction`       | TEXT    |                          |
| `pressure_mb`          | REAL    |                          |
| `visibility_km`        | REAL    |                          |
| `uv_index`             | REAL    |                          |
| `weather_description`  | TEXT    |                          |
| `is_day`               | INTEGER | 1 = day, 0 = night       |
| `heat_index`           | TEXT    | `High` or `Normal`       |
| `ingested_at`          | TEXT    | UTC ingestion timestamp  |

## Sample Output

Example row (illustrative only):

| city   | country   | temperature_c | humidity_percent | heat_index | ingested_at           |
|--------|-----------|---------------|------------------|------------|------------------------|
| Lahore | Pakistan  | 34.2          | 55               | High       | 2026-05-14 06:00:15 UTC |

## GitHub Actions

The workflow **Weather ETL Pipeline** (`.github/workflows/etl.yml`) runs on every push to `main` and on a daily schedule at **06:00 UTC**. It checks out the code, sets up Python 3.11, installs dependencies from `requirements.txt`, runs `pytest`, then executes `python -m src.pipeline` using the repository secret `WEATHERSTACK_API_KEY`. On scheduled runs only, it uploads `logs/pipeline.log` as a workflow artifact for inspection.

## Author

**Muhammad Fasih Ud Din** — ITU Lahore
