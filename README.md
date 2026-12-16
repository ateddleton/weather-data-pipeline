# Weather Data Pipeline

An automated ETL pipeline that pulls hourly weather data for five US cities from a public API, loads it into a PostgreSQL database, and models it into analysis-ready tables using a layered `raw` → `staging` → `marts` design.

**Stack:** Python · PostgreSQL · SQL · SQLAlchemy · Windows Task Scheduler · Git

> **Status:** Pipeline, scheduling, and SQL models are working. Dashboard is in progress (see [Dashboard](#dashboard)).

---

## Why I built this

I wanted a project that goes beyond a one-off analysis and shows the full path data takes in a real analytics team: extracting from a source system, loading it reliably, cleaning and modeling it, and making it ready for reporting. The pipeline runs on a schedule, so the dataset grows every day and the analysis stays current.

## Architecture

```mermaid
flowchart LR
    A[Open-Meteo API] -->|Python: requests| B[(raw.weather_hourly)]
    B -->|SQL view| C[staging.weather_hourly]
    C -->|SQL view| D[marts.daily_city_weather]
    D --> E[Dashboard]
    F[Windows Task Scheduler<br/>daily at 6 AM] -.triggers.-> A
```

| Layer | Schema | What it holds |
|---|---|---|
| Raw | `raw` | Data exactly as it arrives from the API, plus a `loaded_at` timestamp |
| Staging | `staging` | Cleaned and typed data with derived fields (date, hour, temperature in °F) |
| Marts | `marts` | Daily per-city summaries ready for analysis and dashboards |

**Infrastructure:** PostgreSQL runs on an Ubuntu virtual machine in VirtualBox, reached from the host machine through a NAT port forward.

## Data source

[Open-Meteo](https://open-meteo.com/) is a free weather API that requires no API key. Each run requests hourly temperature, precipitation, and wind speed for the past 7 days plus the current day, for five cities: New York, Chicago, Houston, Denver, and Seattle.

## Key design decisions

- **Idempotent loads.** The `raw` table has a primary key on `(city, observed_at)`, and the loader uses `INSERT ... ON CONFLICT DO UPDATE`. Running the pipeline repeatedly never creates duplicates, and it safely overwrites rows when the API revises values.
- **Self-healing schedule.** Each run re-fetches the last 7 days, so if the machine is off for a few days, the next successful run backfills the gap automatically.
- **Layered modeling.** Keeping raw data untouched means any cleaning logic can be changed and re-applied without re-fetching anything. Use this to experiment with cleaning logic
- **Forecasts excluded from analysis.** The API response for "today" includes forecast values for hours that haven't happened yet. The staging view filters to observations at or before the current UTC time, so analysis only reflects what has actually occurred.
- **Completeness flag.** The marts view includes `hours_reported`, so partial days (like today) can be filtered out with `hours_reported = 24`.
- **Secrets stay out of the repo.** Database credentials are loaded from a `.env` file that is excluded by `.gitignore`.

## Data quality issues I found

**VM clock drift.** After the database VM was reset, the staging and marts layers returned zero rows even though `raw` held all 960 loaded rows. Investigating showed the VM's system clock was several days behind real time, so Postgres treated every observation as being in the future and the "no forecasts" filter removed all of it. Enabling NTP time sync on the VM fixed it. It's a good example of how a silent infrastructure problem can produce empty output without raising any error, and it's why the pipeline benefits from row-count checks between layers.

## Project structure

```
.
├── README.md
├── requirements.txt
├── run_pipeline.bat        # Wrapper used by the scheduled task
├── SQL/
│   ├── raw.weather_hourly.sql          # Table definition
│   ├── staging.weather.sql             # Cleaned view
│   └── marts.daily_city_weather.sql    # Daily summary view
└── src/
    ├── pipeline.py         # Extract + load
    └── test_connection.py  # Connection check
```

## Getting started

### Prerequisites

- Python 3.10+
- A PostgreSQL server you can connect to (developed against PostgreSQL 18)

### 1. Clone and install

```bash
git clone https://github.com/ateddleton/weather-data-pipeline.git
cd weather-data-pipeline
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

### 2. Create the database

Run as a Postgres admin, choosing your own password:

```sql
CREATE USER analyst WITH PASSWORD 'choose-a-strong-password';
CREATE DATABASE portfolio OWNER analyst;
\c portfolio
CREATE SCHEMA raw AUTHORIZATION analyst;
CREATE SCHEMA staging AUTHORIZATION analyst;
CREATE SCHEMA marts AUTHORIZATION analyst;
```

Then, connected to the `portfolio` database, run the files in `SQL/` in this order:

1. `raw.weather_hourly.sql`
2. `staging.weather.sql`
3. `marts.daily_city_weather.sql`

### 3. Configure credentials

Create a `.env` file in the project root (it is git-ignored):

```
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=portfolio
DB_USER=analyst
DB_PASSWORD=your-password
```

### 4. Run the pipeline

```bash
python src/pipeline.py
```

Expected output: one `loaded 192 rows` line per city on the first run (8 days × 24 hours).

### 5. Schedule it (Windows)

Edit the path in `run_pipeline.bat`, then register a daily task:

```
schtasks /create /tn "WeatherPipeline" /tr "C:\path\to\project\run_pipeline.bat" /sc daily /st 06:00
```

Output is appended to `logs\pipeline.log`.

## Example queries

Latest daily summaries (complete days only):

```sql
SELECT city, observed_date, avg_temp_c, total_precip_mm, max_wind_kmh, windiest_hour
FROM marts.daily_city_weather
WHERE hours_reported = 24
ORDER BY observed_date DESC, city;
```

## Dashboard

*In progress.* Planned questions the dashboard will answer:

- Which city has the most volatile temperatures?
- How do rainfall totals compare across cities?
- At what hour is each city typically windiest?

<!-- Add a screenshot here once the dashboard is built:
![Dashboard](docs/dashboard.png)
-->

## Findings

*To be added once enough data has accumulated.*

## Possible improvements

- Add automated data quality checks (row counts per layer, missing hours, out-of-range values)
- Add alerting when a scheduled run fails
- Expand to more cities and variables, and backfill history from Open-Meteo's historical API
- Convert the SQL views into dbt models with tests
- Move scheduling to a tool such as Airflow or cron on an always-on host

## Author

**Andrew Teddleton** · [LinkedIn](https://www.linkedin.com/in/andrew-teddleton-968748315/) · [GitHub](https://github.com/ateddleton)
