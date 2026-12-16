import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

API_URL = "https://api.open-meteo.com/v1/forecast"
CITIES = {
    "New York": (40.71, -74.01),
    "Chicago": (41.88, -87.63),
    "Houston": (29.76, -95.37),
    "Denver": (39.74, -104.99),
    "Seattle": (47.61, -122.33),
}

UPSERT = text("""
    INSERT INTO raw.weather_hourly
        (city, observed_at, temperature_c, precipitation_mm, wind_speed_kmh)
    VALUES
        (:city, :observed_at, :temperature_c, :precipitation_mm, :wind_speed_kmh)
    ON CONFLICT (city, observed_at) DO UPDATE SET
        temperature_c    = EXCLUDED.temperature_c,
        precipitation_mm = EXCLUDED.precipitation_mm,
        wind_speed_kmh   = EXCLUDED.wind_speed_kmh,
        loaded_at        = now()
""")


def get_engine():
    url = URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        database=os.getenv("DB_NAME"),
    )
    return create_engine(url)


def extract(lat, lon):
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,precipitation,wind_speed_10m",
        "past_days": 7,
        "forecast_days": 1,
        "timezone": "UTC",
    }
    resp = requests.get(API_URL, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()["hourly"]


def to_rows(city, hourly):
    return [
        {
            "city": city,
            "observed_at": t,
            "temperature_c": temp,
            "precipitation_mm": precip,
            "wind_speed_kmh": wind,
        }
        for t, temp, precip, wind in zip(
            hourly["time"],
            hourly["temperature_2m"],
            hourly["precipitation"],
            hourly["wind_speed_10m"],
        )
    ]


def main():
    engine = get_engine()
    for city, (lat, lon) in CITIES.items():
        rows = to_rows(city, extract(lat, lon))
        with engine.begin() as conn:
            conn.execute(UPSERT, rows)
        print(f"{city}: loaded {len(rows)} rows")


if __name__ == "__main__":
    main()