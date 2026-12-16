CREATE OR REPLACE VIEW staging.weather_hourly AS
SELECT
    city,
    observed_at,
    observed_at::date                              AS observed_date,
    EXTRACT(HOUR FROM observed_at)::int            AS observed_hour,
    temperature_c,
    ROUND(temperature_c * 9.0 / 5 + 32, 1)         AS temperature_f,
    COALESCE(precipitation_mm, 0)                  AS precipitation_mm,
    wind_speed_kmh,
    loaded_at
FROM raw.weather_hourly
WHERE temperature_c IS NOT NULL
  AND observed_at <= (now() AT TIME ZONE 'UTC');