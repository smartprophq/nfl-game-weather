# Data dictionary

Twelve files in `data/`. The two main ones are `nfl_game_weather.csv` (one row per game) and `stations.csv` (one row per US stadium with an outdoor or open-roof game); the others are described at the end. Three files are OpenStreetMap-derived and under the ODbL 1.0 ((c) OpenStreetMap contributors; see `ORIENTATION-LICENSE.md`): `stadium_orientation.csv`, `nfl_game_wind_components.csv` and `stadium_crosswind_share.csv`. `nfl_game_weather.csv` contains no OpenStreetMap-derived value; everything else is CC BY 4.0. CSV, UTF-8, comma-separated, a header row, `\n` line endings. Blank cell = not available. Booleans are `True` / `False`.

## How each row is built

1. **Games** come from nflverse `games.csv` (CC BY 4.0), all game types (REG, WC, DIV, CON, SB), seasons 2014 to 2025 complete, plus 2026 games with a kickoff before 2026-12-03 00:00 ET (`season_complete` = False for 2026).
2. **Kickoff** = `gameday` + `gametime` (US Eastern, as nflverse records it) converted to UTC. **Window** = kickoff to kickoff + 3 h 30 min. Weather delays and overtime are not adjusted for.
3. **Roof.** `roof_actual` (the nflverse `roof`, unless `data/venue_overrides.csv` gives a sourced roof state for that game) = dome or closed gives `weather_status = indoor`, weather columns blank, `category = indoor`. `roof_actual` = outdoors or open is computed. (Open-roof games are treated as outdoor, as in the wind study; rain on an open roof counts.) A retractable roof with no source on its state would be `roof_state_unknown` (weather filled, flagged); none at present.
4. **Games played outside the US** (nflverse stadium ids in London, Mexico City, Frankfurt, Munich, Sao Paulo, Rio de Janeiro, Melbourne, Paris, Madrid, plus 8 neutral-site games that nflverse lists under the home team's US stadium id although they were played abroad, with the real venue in `data/venue_overrides.csv`) have no ASOS station. Their weather comes from Meteostat (item 7). `data/neutral_site_verification.csv` lists all 75 nflverse neutral-site games (`location` = Neutral) and how each was checked.
5. **Station.** Each outdoor US stadium has a primary station (the nearest well-instrumented major-airport ASOS, 1.1 to 32.5 km away) and a fallback station (`data/stations.csv`). The primary is used unless it has fewer than 3 routine reports in the game window; then the fallback is tried; if it also has fewer than 3, `weather_status = insufficient_obs` and the weather columns are blank (`station_id` is then the primary).
6. **Observations** are from the Iowa Environmental Mesonet ASOS archive (public domain; NWS/FAA ASOS data). Two requests per station-season (routine METARs, `report_type=3`; special reports, `report_type=4`), UTC, trace as `T`, missing as `M`. Station ids in this dataset are ICAO codes (`KSEA`); the IEM id is the code without the leading K.
7. **Meteostat (games outside the US).** Hourly bulk files `https://bulk.meteostat.net/v2/hourly/{year}/{station}.csv.gz` (CC BY 4.0, https://meteostat.net), UTC, metric units; one station per venue (`data/venues_international.csv`), with a fallback station only for Mexico City (76679 when 76680 has fewer than 3 hourly rows in the window). Window and rules as for ASOS, with these differences. (a) Precipitation: the row stamped hour h is the hour ending at h (checked against IEM at Newark); each row is weighted by its overlap with the window; mm are divided by 25.4. (b) Wind speed, gust and temperature are the readings stamped on the hour (km/h divided by 1.609344 for mph; degrees C converted to F); `n_obs_routine` and `n_obs_total` are the hourly rows with a wind speed in the window, at least 3 needed. (c) `rain`, `snow`, `thunder` come from Meteostat condition codes `coco` ([codes](https://meteostat.net/docs/formats)): rain 7, 8, 9, 10, 11, 17, 18; snow 14, 15, 16, 21, 22; other precipitation (sleet, hail) 12, 13, 19, 20, 24; thunder 25, 26, 27. Codes are used only when at least 3 of every 4 hourly rows in the window have one; otherwise `rain`, `snow` and `thunder` are blank. (d) `gust_mph_max` is filled only when at least half of the station's hourly rows have a gust value in the game's season window (September 1 to the end of February); `gust_reported` is blank otherwise. (e) `precip_trace` is always blank. (f) `category` uses the same thresholds; it is blank if the window has neither a precipitation amount nor condition codes.
8. **Routine reports** are the hourly METARs (the :5x reports, one per hour). Specials are unscheduled reports (SPECI) issued when conditions change.
9. **Field axis and wind components** are not in this file. They are in `data/nfl_game_wind_components.csv` (ODbL 1.0), one row per game whose venue has a field axis (join on `game_id`): `venue_id` (the stadium id for US games, the venue key for games abroad; for the 8 overridden games the venue actually played in), `field_axis_deg` (from `data/stadium_orientation.csv`), `crosswind_mph` = |`wind_mph_mean` x sin(`wind_dir_deg` - `field_axis_deg`)| and `along_field_mph` = |`wind_mph_mean` x cos(`wind_dir_deg` - `field_axis_deg`)|, rounded to 0.1 mph. The two components are blank when `wind_dir_deg` or the weather is blank (calm or variable wind has no direction; games with `international_no_data`); they are absolute values and square-sum to the mean wind squared, up to rounding. Indoor games and venues without an axis have no row.

## `nfl_game_weather.csv`

| Column | Type | Description |
|---|---|---|
| `game_id` | text | nflverse game id, e.g. `2017_08_ATL_NYJ` |
| `season` | int | NFL season |
| `game_type` | text | REG, WC, DIV, CON or SB |
| `week` | int | nflverse week number (playoff rounds continue the numbering) |
| `gameday` | date | Local calendar date of the game as nflverse records it (YYYY-MM-DD) |
| `kickoff_utc` | text | Scheduled kickoff, UTC, `YYYY-MM-DDTHH:MMZ` |
| `away_team`, `home_team` | text | nflverse team abbreviations |
| `stadium_id` | text | nflverse stadium id |
| `stadium` | text | Stadium name as nflverse records it for that game (unchanged, even where `venue_actual` differs) |
| `venue_actual` | text | Where the game was actually played: the venue from `data/venue_overrides.csv` for the 8 overridden games, otherwise the same as `stadium` |
| `roof` | text | nflverse roof: outdoors, open, closed or dome. Copied as is, so for the 8 overridden games it describes the venue nflverse lists, not `venue_actual` |
| `roof_actual` | text | The roof used to decide indoor or outdoor: the same as `roof`, except for 8 games where `data/venue_overrides.csv` (14 rows in all) gives a sourced roof state that differs from it (outdoors, open or closed). Blank for an override to another venue without a roof source |
| `surface` | text | nflverse playing surface, copied as is (some nflverse values carry a trailing space, e.g. `grass `) |
| `station_id` | text | ICAO id of the ASOS station used for US games (blank for indoor games); for games outside the US the Meteostat station id (e.g. `03772`, `EGLC0`) |
| `station_name` | text | IEM or Meteostat station name |
| `station_km` | float | Great-circle distance in km from the stadium to that station (1 decimal) |
| `used_fallback` | bool | True if the fallback station was used because the primary had fewer than 3 routine (or, for Meteostat, hourly) reports in the window |
| `n_obs_routine` | int | Routine reports with a timestamp inside the window (Meteostat: hourly rows with a wind speed) |
| `n_obs_total` | int | Routine plus special reports inside the window |
| `temp_f_mean` | float | Mean air temperature, degrees F, routine reports in the window (1 decimal) |
| `wind_mph_mean` | float | Mean sustained wind speed, mph (knots x 1.15078), routine reports in the window; calm counts as 0 |
| `wind_dir_deg` | int | Direction the wind blows **from**, degrees 0-359 (0 = north, 90 = east), speed-weighted vector mean of the routine reports in the window. Blank if calm all window, or if no report in the window had both a speed above 0 and a direction (variable wind is reported without a direction) |
| `gust_mph_max` | float | Highest reported gust, mph (knots x 1.15078), over routine and special reports in the window. An ASOS METAR carries a gust only when the wind varies enough between peaks and lulls to meet the reporting criteria, so blank means no gust was reported, not a calm game |
| `gust_reported` | bool | True if any report in the window carried a gust |
| `precip_in` | float | Liquid-equivalent precipitation in inches over the window (3 decimals). See precipitation rule below. Blank if fewer than 2 overlapping hours had a precipitation value (Meteostat: blank for stations and years without precipitation values) |
| `precip_trace` | bool | True if any overlapping routine report in the window reported a trace (less than 0.005 in). Traces count as 0 in `precip_in` |
| `hours_with_precip` | int | Count of hour bins that overlap the window and either had measured precipitation above 0 or a rain/snow/other precipitation code in a report |
| `rain` | bool | A rain code (RA, DZ, SHRA, TSRA, FZRA, FZDZ, UP) appeared in any routine or special report in the window |
| `snow` | bool | A snow code (SN, SG, SHSN) appeared in any routine or special report in the window. Blowing or drifting snow alone does not count |
| `thunder` | bool | A thunderstorm code (TS, including TSRA) appeared in the window. Vicinity thunderstorms (VCTS) do not count |
| `category` | text | One of `indoor`, `dry`, `light_rain`, `heavy_rain`, `snow`, `other`. See classification below. Blank for insufficient observations, non-US games without data, and Meteostat games with neither a precipitation amount nor condition codes |
| `nflverse_wind` | float | nflverse `wind` (mph, as recorded by nflverse), for comparison |
| `nflverse_temp` | float | nflverse `temp` (F), for comparison |
| `weather_status` | text | `ok` (IEM), `indoor`, `ok_meteostat` (non-US, Meteostat wind, temperature and precipitation), `ok_meteostat_no_precip` (non-US, wind and temperature only, no precipitation values at that station and year), `roof_state_unknown` (retractable roof, no source on its state; weather filled; none at present), `international_no_data` (non-US, no hourly data: Meteostat files end 2026-03-10, or no hourly station), `international_no_asos` (non-US with no matched venue; none at present), `insufficient_obs`, `neutral_site_unmapped` (a venue override to a US venue that has no station in the map; none at present) |
| `weather_source` | text | `IEM ASOS` or `Meteostat`; blank for indoor games and games with no data |
| `season_complete` | bool | False for the in-progress 2026 season |

### Precipitation rule

`precip_in` sums the one-hour precipitation value (`p01i`) of the **routine** hourly reports only (specials are skipped because they report accumulation since the last routine report, which would double count). Each routine report at time t is assigned to the hour-ending bin ending at ceil(t), for example the 17:53 report covers 17:00-18:00 UTC. Each bin is weighted by the fraction of that hour that overlaps the 3.5-hour window (so a window starting at 18:00 counts the 18:53, 19:53 and 20:53 reports fully and the 21:53 report at half weight). If two routine reports land in one bin, the larger value is used. A trace (`T`) is 0 with `precip_trace` = True. ASOS gauges under-read snowfall, so snow is identified from present-weather codes, not from depth.

### Classification (`category`)

1. `snow` if any snow code appeared in the window (this includes rain/snow mixes).
2. else rain if any rain code appeared: `light_rain` if `precip_in` is below 0.10 in (or blank), otherwise `heavy_rain`.
3. else, if `precip_in` is above 0 and there were no precipitation codes at all: `snow` when the window's mean temperature is 34 F or lower, otherwise rain (light/heavy by `precip_in`).
4. else `other` if only other-precipitation codes (ice pellets PL, hail GR/GS, ice crystals IC) appeared, or measurable precipitation fell with such codes.
5. else `dry` (zero or trace, no codes).

Rain and snow are mutually exclusive in `category` (snow wins), but the `rain` and `snow` columns are independent flags.

## `stations.csv`

| Column | Description |
|---|---|
| `stadium_id`, `stadium` | nflverse stadium id and its most recent name |
| `lat`, `lon` | Stadium coordinates (degrees) |
| `station_id`, `station_name`, `station_lat`, `station_lon` | Primary ASOS station (ICAO id, IEM name and coordinates) |
| `station_km` | Distance from the stadium to the primary station, km |
| `fallback_station_id` | ICAO id of the fallback station |
| `seasons_used` | Seasons (semicolon-separated) with at least one computed game at this stadium |

## Other files

- `data/venue_overrides.csv`: `game_id`, `kind` (`venue` = real venue differs from nflverse's; `roof` = only the roof state differs), `actual_venue`, `city`, `country`, `source_url`, `note`, `actual_stadium_id` (blank: no US venue is mapped), `roof_actual`, `roof_source_url`, `roof_basis` (`source_states` = a source says it; `no_closable_roof_found` = sources describe a roof over the stands (or none) and none that closes or covers the pitch; `not_checked`: no game uses it now), `roof_note`.
- `data/venues_international.csv`: one row per non-US venue: `venue_key`, `venue`, `city`, `country`, `lat`, `lon`, `local_tz`, `source_url` (coordinates), `roof_infobox_wikipedia`, `roof_description`, `roof_source_url`, `roof_state_at_nfl_games`, `nflverse_roof_values`, `roof_actual_values`, Meteostat station (`meteostat_station_id`, `station_name`, `station_icao`, `station_lat`, `station_lon`, `station_km`), `fallback_station_id`, `nfl_games_in_data`, `seasons_with_games`, `games_weather_filled`, `years_with_wind_2014_2025`, `years_with_precip_2014_2025`, `years_with_gust_2014_2025` (seasons in which at least half of the hourly rows from September 1 to the end of February have a gust value; the wind and precipitation lists use at least half of the September to December hours), `precip_share_sep_dec_2014_2025`, `gust_share_sep_dec_2014_2025`.
- `data/meteostat_station_year_coverage.csv`: one row per Meteostat station and year, September to December. `station_id`, `station_name`, `used_for` (venue, fallback or cross-check station), `year`, `rows_sep_dec` (hourly rows), and the share of rows with a value: `wind_share`, `precip_share`, `precip_positive_share` (precipitation above 0), `gust_share`, `condition_code_share`.
- `data/neutral_site_verification.csv`: the 75 nflverse games with `location` = Neutral: `game_id`, `gameday`, `game_type`, `nflverse_stadium_id`, `nflverse_stadium`, `roof`, `weather_status_now` (the game's `weather_status` in `nfl_game_weather.csv`, refreshed by `build.py`), `check` (`verified` or `OVERRIDE`), `result`, `source_url`, `note`.
- `data/venue_climatology_international.csv` (13 venues, September to December; `source` = Meteostat, `month` = local calendar month 1 to 12) and `data/venue_climatology_us.csv` (30 stadiums, September to January; `source` = IEM ASOS): per venue and month, using readings stamped 13:00 to 21:00 local time (precipitation, which is for the hour ending at the stamp, uses 14:00 to 21:00) over the 2014 to 2025 seasons. Columns: `hours_sampled` (hours with a wind speed), `rain_hours_sampled`, `rain_hour_share` (share of hours with measurable rain: Meteostat 0.1 mm or more, IEM 0.01 in or more), `rain_hour_share_ge_0p01in` (0.254 mm or more, the same on both sources), `wind_mph_mean`, `wind_mph_p90`, `gust_nonnull_share`, `gust_mph_mean`, `gust_mph_p90` (conditional on a gust being reported: ASOS and some Meteostat series report a gust only when criteria are met), `temp_f_mean`, `prevailing_wind_from_deg` (speed-weighted vector mean, direction the wind blows from), and the years used (`seasons_with_wind`, `seasons_with_precip`, `seasons_with_gust` for Meteostat; `seasons` for IEM). Station-years with fewer than 80% of the hourly rows (3-hourly reporting) are excluded. The US table uses the IEM routine reports of the primary station for seasons present in the download cache.

- `data/stadium_orientation.csv`: `venue_id` (nflverse stadium id for the 30 US stadiums, venue key for the 13 non-US venues), `venue`, `venue_kind` (`US` or `international`), `osm_way_id` (the OpenStreetMap way), `field_axis_deg` (long axis, degrees clockwise from true north, 0 to 179.9; blank where no pitch was found), `method` (`osm_pitch_american_football` or `osm_pitch_other_sport`: the chosen pitch was tagged American football, or another sport such as soccer or rugby), `osm_last_edit` (timestamp of the way's last edit), `pitch_sport_tag` (the `sport` tag on the way), `pitch_area_m2`, `pitch_length_m`, `pitch_width_m` (the minimum-area rotated rectangle around the outline), `pitch_centroid_m_from_stadium_point` (distance from the stadium coordinates in `stations.csv` or `venues_international.csv`), `candidate_pitches` (pitches of the right size within 100 m), `note` (why the axis is blank), `attribution`. Pitches are closed `leisure=pitch` ways of 3,500 to 12,000 square metres within 400 m of the stadium point (Overpass API), centre within 100 m, American football preferred, then the nearest; cricket, baseball, softball, athletics and Australian-football pitches are skipped. **(c) OpenStreetMap contributors, ODbL 1.0.** Pitches are used only if their centre is within 100 m of the stadium point (a rule to avoid taking a practice field beside a stadium), and cricket, baseball, softball, athletics and Australian-football pitches are skipped.
- `data/nfl_game_wind_components.csv` (OpenStreetMap-derived, ODbL 1.0): `game_id`, `venue_id`, `field_axis_deg` (degrees clockwise from true north, 0 to 179.9; a line, the two end zones are not distinguished), `crosswind_mph`, `along_field_mph` (see item 9 above; mph, 1 decimal; airport wind projected onto the field axis, not a field-level reading; not signed, so headwind and tailwind are not separated). 2,259 rows.
- `data/stadium_wind_summary.csv`: one row per US stadium with outdoor or open-roof games where both the airport and the nflverse wind exist (`weather_status` = ok): `stadium_id`, `stadium`, `station_id`, `station_km`, `n_games`, `airport_median_mph` (median of `wind_mph_mean`), `gamebook_median_mph` (median of `nflverse_wind`, the gamebook weather line via Pro Football Reference; its measurer and location are not documented), `ratio_of_medians_gamebook_to_airport`, `pearson_r` (airport mean wind against the nflverse value), `share_gamebook_above_airport` (share of games with the nflverse value above the airport mean; the nflverse value is a whole number), (CC BY 4.0; no OpenStreetMap-derived value).
- `data/stadium_crosswind_share.csv` (OpenStreetMap-derived, ODbL 1.0): `stadium_id`, `stadium`, `median_crosswind_share` (median of `crosswind_mph` / `wind_mph_mean` over the same games as `stadium_wind_summary.csv`, i.e. the median of |sin(angle)|; blank where there is no field axis), `n_games_with_crosswind`.
- `analysis/fg_wind/results.md` and `analysis/fg_wind/fg_wind.py` (not in `data/`): the field-goal test; see `README.md`.

## Known limits

- The station is an airport 1.1 to 34.0 km away (the farthest primary station is 32.5 km; one fallback game is at 34.0 km). A shower can hit the airport and miss the stadium, or the reverse.
- Precipitation uses routine hourly reports, so a short shower between two reports can be missed; the codes in specials help for `rain`/`snow`, but not for `precip_in`.
- The window is scheduled kickoff + 3.5 h, not adjusted for delays, overtime or long games.
- Wind and temperature are means of hourly reports, not stadium-level measurements.
- International weather: one station per venue, 3.8 to 20.9 km away (17.2 km at most for the games with data); precipitation missing before 2021 or 2022 for most stations; Meteostat may fill gaps with model data and the legacy files carry no source flag; Meteostat files end 2026-03-10.
- Field axis and the wind components: OpenStreetMap pitch outlines are volunteer-edited; ten venues have no axis (eight US, two non-US, see `stadium_orientation.csv`); the wind direction is the airport's, so crosswind and along-field are projections of an airport wind, not field-level readings.
- No forecast data: these are observations.
