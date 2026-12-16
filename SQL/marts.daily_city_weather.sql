CREATE OR REPLACE VIEW marts.daily_city_weather AS
WITH daily AS (
    SELECT
        city,
        observed_date,
        ROUND(AVG(temperature_c), 1)    AS avg_temp_c,
        MIN(temperature_c)              AS min_temp_c,
        MAX(temperature_c)              AS max_temp_c,
        ROUND(SUM(precipitation_mm), 1) AS total_precip_mm,
        MAX(wind_speed_kmh)             AS max_wind_kmh,
        COUNT(*)                        AS hours_reported
    FROM staging.weather_hourly
    GROUP BY city, observed_date
),
windiest AS (
    SELECT DISTINCT ON (city, observed_date)
        city,
        observed_date,
        observed_hour AS windiest_hour
    FROM staging.weather_hourly
    ORDER BY city, observed_date, wind_speed_kmh DESC NULLS LAST
)
SELECT d.*, w.windiest_hour
FROM daily d
JOIN windiest w USING (city, observed_date);