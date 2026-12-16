CREATE TABLE IF NOT EXISTS raw.weather_hourly (
    city              TEXT        NOT NULL,
    observed_at       TIMESTAMP   NOT NULL,
    temperature_c     NUMERIC(5,2),
    precipitation_mm  NUMERIC(6,2),
    wind_speed_kmh    NUMERIC(6,2),
    loaded_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (city, observed_at)
);