# NFL game weather: precipitation, gusts and wind direction for every outdoor game, 2014–2026

One row per NFL game (regular season and playoffs, 3,474 games), with weather measured at the nearest airport weather station over the kickoff-to-kickoff-plus-3.5-hours window. US games come from the Iowa Environmental Mesonet ASOS archive; games played abroad come from Meteostat hourly data, and there are team-agnostic weather tables (climatology) for the 13 non-US venues and the 30 US outdoor stadiums. Open data: CSV, a rerunnable build script, a validation report.

## What it adds to nflverse

nflverse `games.csv` has two weather fields, `temp` and `wind` (a speed). The best-known open game-weather repository, [ThompsonJamesBliss/WeatherData](https://github.com/ThompsonJamesBliss/WeatherData), has data through 2020 (last commit October 2021). This dataset adds, for every outdoor or open-roof game in the US (weather from the nearest airport station, Iowa Environmental Mesonet ASOS archive):

- **Precipitation** in inches over the game window, plus a trace flag and the number of hours with precipitation
- **Rain / snow / thunder flags** from present-weather codes, and a single `category` (dry, light_rain, heavy_rain, snow, other)
- **Peak gust** (mph) and whether any gust was reported
- **Wind direction** (degrees the wind blows from), as a speed-weighted vector mean
- Mean temperature and mean sustained wind from the same station, next to the nflverse values for comparison
- **Field axis, crosswind and along-field wind** (mph), in separate OpenStreetMap-derived files (`data/stadium_orientation.csv`, `data/nfl_game_wind_components.csv`; see "Field orientation"), so `nfl_game_weather.csv` itself carries no OpenStreetMap value
- The station used, its distance from the stadium, and whether the fallback station was needed
- 2025 and the first 12 weeks of 2026 (games with kickoff before 2026-12-03)

## Files

| File | What |
|---|---|
| `data/nfl_game_weather.csv` | One row per game, 37 columns (see `DATA_DICTIONARY.md`) |
| `data/venue_overrides.csv` | 14 rows. 8 games nflverse lists under a US stadium although they were played abroad (real venue, source URL) plus 6 roof-only rows (roof state at the game, source URL) |
| `data/venues_international.csv` | The 13 non-US venues: coordinates, roof, Meteostat station, distance, data years |
| `data/venue_climatology_international.csv` | Team-agnostic weather by month (Sep to Dec) for the 13 non-US venues at NFL kickoff hours |
| `data/venue_climatology_us.csv` | The same table for the 30 US stadiums (Sep to Jan) from the IEM data, so the two compare |
| `data/meteostat_station_year_coverage.csv` | Share of non-empty values per Meteostat station and year |
| `data/neutral_site_verification.csv` | All 75 nflverse neutral-site games, each checked against a source |
| `data/stations.csv` | Stadium to station mapping, 30 stadiums |
| `data/stadium_orientation.csv` | **ODbL 1.0.** Field axis (degrees from true north) for 22 US stadiums and 11 non-US venues, from OpenStreetMap pitch outlines, with the way id and last-edit date. See `ORIENTATION-LICENSE.md` |
| `data/nfl_game_wind_components.csv` | **ODbL 1.0.** One row per game whose venue has a field axis (2,259 rows): `game_id`, `venue_id`, `field_axis_deg`, `crosswind_mph`, `along_field_mph`. Join to `nfl_game_weather.csv` on `game_id` |
| `data/stadium_wind_summary.csv` | Per US stadium: airport wind against the nflverse (gamebook) wind (CC BY 4.0) |
| `data/stadium_crosswind_share.csv` | **ODbL 1.0.** Per US stadium: median share of the airport wind that blows across the field |
| `analysis/fg_wind/` | Field-goal test: which wind measure best predicts a missed kick (`fg_wind.py`, `results.md`) |
| `scripts/build.py` | Downloads (cached) and builds the dataset; rerunnable |
| `scripts/orientation.py` | Queries OpenStreetMap (Overpass) for each venue's pitch outline and writes `stadium_orientation.csv` |
| `scripts/stadium_wind.py` | Writes `stadium_wind_summary.csv` |
| `scripts/validate.py` | Writes `validation.md` |
| `DATA_DICTIONARY.md` | Every column, units and rules |
| `validation.md` | Coverage by season, comparison with a second build, spot checks |
| `LICENSE`, `DATA-LICENSE.md`, `ORIENTATION-LICENSE.md` | Code: MIT. Data: CC BY 4.0, except the three OpenStreetMap-derived files (ODbL 1.0: (c) OpenStreetMap contributors) |

## Coverage (2014 to 2026-12-02)

| | Games |
|---|---|
| All games | 3,474 |
| Indoor (dome or closed roof, by nflverse or by a source in `venue_overrides.csv`): weather columns blank | 972 |
| Outdoor or open roof, US: weather computed from IEM | 2,449 |
| Played outside the US, outdoor or open roof, weather from Meteostat | 44 (22 with a precipitation amount, 22 with wind and temperature only) |
| Played outside the US, no data (8 games after the Meteostat files end on 2026-03-10, 1 game in Mexico City in 2016 where the station reported every 3 hours) | 9 |
| Outdoor US games with too few observations | 0 |

Of the 2,449 computed US games: 2,049 dry, 251 light rain (under 0.10 in), 84 heavy rain (0.10 in or more), 65 snow. 5 games used the fallback station. Of the 22 international games with a precipitation amount: 16 dry, 6 light rain. Per-season counts are in `validation.md`. Season 2026 is in progress (`season_complete` = False).

## Method

- **Window.** Kickoff (nflverse `gameday` + `gametime`, US Eastern, converted to UTC) to kickoff + 3 h 30 min.
- **Weather data.** [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/) ASOS archive, which republishes NWS/FAA airport observations. Hourly routine reports and special reports: two requests per station-season (routine, then special), about 630 requests in total.
- **Station.** Nearest well-instrumented major-airport station (1.1 to 34.0 km from the stadium, median 14.1 km; the farthest primary station is 32.5 km, one fallback game is at 34.0 km) with a second station as fallback if the first has fewer than 3 routine reports in the window.
- **Precipitation.** Sum of the one-hour gauge values on the routine hourly reports, each hour weighted by how much of it overlaps the window. Traces count as 0.
- **Codes.** Rain, snow and thunder come from the present-weather codes in routine and special reports.
- **International games.** Meteostat hourly bulk files (see "International games"), same window and rules, with unit conversion.
- **Category.** Snow if any snow code; else rain (light below 0.10 in, heavy 0.10 in or more) if any rain code; else, for measurable precipitation with no code, snow at 34 F or colder and rain above; else dry.

Full rules and every column are in `DATA_DICTIONARY.md`.

## International games

Non-US METARs carry no precipitation amount (IEM fills the gauge field with 0.00), so games played outside the US use [Meteostat](https://meteostat.net) hourly data (CC BY 4.0), one station per venue (`data/venues_international.csv`, 3.8 to 20.9 km from the venue, at most 17.2 km for the games with data; Mexico City falls back to the airport, 76679, when the primary station has fewer than 3 hourly rows). Same window and rules as the US games: Meteostat's hourly precipitation row at hour h is the hour ending at h (checked against IEM at Newark), so each hour is overlap-weighted like the US precipitation; millimetres are converted to inches and km/h to mph. Rain, snow and thunder come from Meteostat condition codes ([documented here](https://meteostat.net/docs/formats): 7-11 and 17-18 rain, 14-16 and 21-22 snow, 12-13, 19-20 and 24 other, 25-27 thunder), used only when at least 3 of every 4 hourly rows in the window carry one.

Which games get what (`weather_status`):

- `ok_meteostat`: wind, temperature and precipitation. 22 games.
- `ok_meteostat_no_precip`: wind and temperature only; Meteostat has no precipitation values for that station and year, so `precip_in` and `category` are blank (rain, snow and thunder flags are filled where condition codes exist). 22 games, all 2014 to 2019, before the stations' precipitation series start.
- `international_no_data`: 9 games. 8 are 2026 games played after the Meteostat bulk files ended (2026-03-10 when built), and 2016_11_HOU_OAK (Mexico City) has no hourly station within range.
- Where a source states the roof was closed (Frankfurt 2023_09, Madrid 2025_11 and 2026_09), the game is `indoor`. Where nflverse labels an international game dome or closed but the venue has no closable roof (Melbourne, Paris, Munich 2026; Berlin and São Paulo 2025), `roof_actual` carries the sourced roof and the game is treated as outdoor. Croke Park (Dublin 2025): roofs sit on top of three of its stands, and no source found says the pitch is covered or that a roof closes, so it is treated as outdoor (the 2025-09-29 Irish Times report describes bright sunshine and rain-free skies). nflverse's own `roof` column is never changed. Sources are in `data/venue_overrides.csv`. No game currently has `roof_state_unknown` (retractable roof, no source on its state).

First year with precipitation and wind values (at least half of the September to December hours) and with gust values (at least half of the hourly rows from September 1 to the end of February of that season, the window a game is filled from), per station:

| Station | Venue(s) | Precipitation | Wind | Gust |
|---|---|---|---|---|
| 03672 Northolt | Wembley | 2022 | 2014 | 2018 |
| 03772 London Heathrow | Twickenham | 2022 | 2014 | 2018 |
| EGLC0 London / Abbey Wood | Tottenham | 2021 | 2014 | none |
| 10868 Muenchen-Oberschleissheim | Allianz Arena | 2014 | 2021 | none |
| 10637 Frankfurt Airport | Deutsche Bank Park | 2014 | 2014 | 2018 |
| 10381 Berlin / Dahlem | Olympiastadion | 2014 | 2018 | 2018 |
| 03969 Dublin Airport | Croke Park | 2022 | 2014 | 2018 |
| 08223 Madrid / Cuatro Vientos | Santiago Bernabeu | 2021 | 2014 | none |
| SBGR0 Sao Paulo / Cumbica | Arena Corinthians | 2021 | 2014 | none |
| 76680 Mexico Central (fallback 76679, airport) | Estadio Azteca | 2022 | 2014 (hourly from 2018) | none |
| 83755 Rio de Janeiro Aeroporto | Maracana | 2022 | 2014 | none |
| 94866 Melbourne Airport | MCG | 2022 | 2014 | none |
| 07150 Paris / Le Bourget | Stade de France | partial (about 55 to 62%) until 2021 | 2014 | none |

Full per-year shares: `data/meteostat_station_year_coverage.csv`. Gusts are blank for stations and seasons without a gust series (`gust_reported` is blank there, not False).

**Climatology.** `data/venue_climatology_international.csv` and `data/venue_climatology_us.csv` give, per venue and month, for hourly readings from 13:00 to 21:00 local time over the 2014 to 2025 seasons: hours sampled, the share of hours with measurable rain, mean and 90th-percentile wind, gust statistics, mean temperature and the prevailing wind direction. The rain thresholds differ by source (Meteostat 0.1 mm, IEM 0.01 in = 0.254 mm), so both files also carry `rain_hour_share_ge_0p01in`, which uses 0.254 mm on both sides. Years without a series are excluded per variable; the `seasons_with_*` columns list the years used. Gust statistics are conditional on a gust being reported, and `gust_nonnull_share` says how often one was.

## Field orientation

`data/stadium_orientation.csv` gives the long axis of each stadium's field in degrees clockwise from true north (0 to 179.9; a line, not a direction, so the two end zones are not distinguished). It is computed from OpenStreetMap: one Overpass query per venue for closed `leisure=pitch` ways within 400 m of the stadium point; a pitch of 3,500 to 12,000 square metres whose centre is within 100 m of the stadium point is taken (one tagged `american_football` first, then the closest), and the axis is the long side of the minimum-area rotated rectangle around its outline. Cricket, baseball, softball, athletics and Australian-football pitches are skipped. For the non-US venues the pitch is usually a soccer or rugby pitch; the NFL field is assumed to lie along it.

- 22 of the 30 US stadium ids and 11 of the 13 non-US venues have an axis. Without one, the axis column is blank and a note says why. No axis: ATL97, BUF00, DAL00, HOU00, IND00, OAK00, PHO00, SDG00, croke, mcg. (Atlanta, Dallas, Indianapolis, Oakland and Croke Park have no pitch of the right size within 400 m; for Buffalo, Houston, Phoenix and San Diego the only one is 225 to 381 m from the stadium point and is not used; the Melbourne Cricket Ground's only outline is a cricket oval, which is skipped.)
- Every row carries the OpenStreetMap way id and its last-edit timestamp, so a value can be checked and corrected on openstreetmap.org. **The OpenStreetMap-derived files, under the Open Database License 1.0 ((c) OpenStreetMap contributors), are exactly three: `data/stadium_orientation.csv`, `data/nfl_game_wind_components.csv` and `data/stadium_crosswind_share.csv`. Everything else is CC BY 4.0.** The main `data/nfl_game_weather.csv` contains no OpenStreetMap-derived value; the game-level axis and wind components are in `nfl_game_wind_components.csv` (join on `game_id`). Statements of the licence are in `ORIENTATION-LICENSE.md`.
- **Check against other published values.** The values were compared, for information only and without copying them, to the field bearings in two public GitHub files (the `heading` column of greerreNFL/Stadiums and the azimuth column of ThompsonJamesBliss/WeatherData, both without a stated license). For the 22 US stadiums where both exist, every axis agrees with both to within 4.2 degrees (mod 180). The comparison is in the build notes, not in this repository.
- In `nfl_game_wind_components.csv`, `crosswind_mph` = |wind x sin(angle)| and `along_field_mph` = |wind x cos(angle)|, where wind is `wind_mph_mean`, angle = `wind_dir_deg` minus `field_axis_deg`. Wind direction is the airport's, so these are a geometric projection of an airport wind, not a measurement at the field. Both are absolute values: direction along the field (headwind or tailwind) is not signed. They are blank when the wind direction or the axis is blank (calm or variable wind has no direction).

## Stadium vs airport wind

For the 25 US outdoor and open-roof stadiums with games in both sources (2,205 games), `data/stadium_wind_summary.csv` compares the airport mean wind (`wind_mph_mean`, from the ASOS hourly reports in the game window) with the nflverse `wind` value. The nflverse value is the gamebook weather line, which comes through Pro Football Reference; **who measures it and where is not documented**, and it is a whole number. Neither value is a measurement at field level, and neither is the truth the other approximates.

- Across the stadiums, the ratio of medians (gamebook over airport) runs from 0.64 to 1.12, median 0.87; it is below 1 at 22 stadiums, above 1 at 3. Per-stadium correlations (Pearson r) run from 0.02 to 0.84.
- The ratio differs by stadium: the gamebook median is lowest relative to the airport at Washington (0.64), Denver (0.65), Seattle (0.65) and Minneapolis (0.65), and highest at Cleveland (1.12) and Green Bay (1.11). The data do not say why (stadium design, where the gamebook value is read, the airport's distance and exposure, or a different averaging all differ).
- `data/stadium_crosswind_share.csv` (`median_crosswind_share`) is the median of |sin(angle)|, the fraction of the airport wind blowing across the field: a value near 0.71 is what wind from uniformly random directions gives; higher means the airport wind tends to blow across the field axis at that stadium, lower that it tends to blow along it.

| Stadium | Station (km) | Games | Airport median mph | Gamebook median mph | Ratio | r | Share gamebook > airport |
|---|---|---|---|---|---|---|---|
| Acrisure Stadium | KPIT (19.0) | 100 | 7.1 | 7.0 | 0.99 | 0.45 | 0.52 |
| Bank of America Stadium | KCLT (9.2) | 97 | 7.3 | 6.0 | 0.82 | 0.79 | 0.34 |
| Empower Field at Mile High | KDEN (32.5) | 100 | 9.2 | 6.0 | 0.65 | 0.38 | 0.29 |
| EverBank Stadium | KJAX (19.5) | 86 | 9.6 | 8.0 | 0.83 | 0.60 | 0.37 |
| GEHA Field at Arrowhead Stadium | KMKC (12.5) | 103 | 9.6 | 9.0 | 0.94 | 0.78 | 0.58 |
| Gillette Stadium | KOWD (13.4) | 105 | 7.3 | 7.0 | 0.96 | 0.70 | 0.58 |
| Hard Rock Stadium | KMIA (20.4) | 93 | 9.6 | 9.0 | 0.94 | 0.70 | 0.54 |
| Highmark Stadium | KBUF (19.0) | 104 | 9.8 | 9.5 | 0.97 | 0.84 | 0.42 |
| Huntington Bank Field | KCLE (16.9) | 94 | 10.7 | 12.0 | 1.12 | 0.73 | 0.63 |
| Lambeau Field | KGRB (6.4) | 101 | 8.1 | 9.0 | 1.11 | 0.72 | 0.59 |
| Levi's Stadium | KSJC (6.3) | 102 | 8.4 | 6.0 | 0.71 | 0.55 | 0.31 |
| Lincoln Financial Field | KPHL (5.9) | 102 | 9.1 | 9.0 | 0.99 | 0.54 | 0.50 |
| Los Angeles Memorial Coliseum | KCQT (1.1) | 31 | 2.3 | 2.0 | 0.87 | 0.23 | 0.39 |
| Lumen Field | KSEA (16.8) | 100 | 7.8 | 5.0 | 0.65 | 0.61 | 0.30 |
| M&T Bank Stadium | KBWI (12.8) | 101 | 7.7 | 7.0 | 0.91 | 0.69 | 0.36 |
| MetLife Stadium | KEWR (16.6) | 190 | 10.0 | 7.0 | 0.70 | 0.67 | 0.27 |
| Nissan Stadium | KBNA (9.1) | 98 | 7.3 | 6.5 | 0.89 | 0.58 | 0.36 |
| Northwest Stadium | KDCA (16.2) | 96 | 9.4 | 6.0 | 0.64 | 0.66 | 0.20 |
| Paycor Stadium | KCVG (14.6) | 98 | 9.2 | 7.0 | 0.76 | 0.77 | 0.30 |
| Qualcomm Stadium | KSAN (8.2) | 24 | 7.9 | 8.0 | 1.01 | 0.02 | 0.58 |
| Raymond James Stadium | KTPA (4.0) | 100 | 6.9 | 6.5 | 0.94 | 0.63 | 0.49 |
| Ring Central Coliseum | KOAK (4.7) | 43 | 10.0 | 8.0 | 0.80 | 0.70 | 0.40 |
| Soldier Field | KMDW (14.1) | 99 | 9.6 | 8.0 | 0.83 | 0.59 | 0.34 |
| StubHub Center | KLGB (12.0) | 21 | 7.3 | 6.0 | 0.82 | 0.64 | 0.33 |
| TCF Bank Stadium | KMSP (10.1) | 17 | 12.4 | 8.0 | 0.65 | 0.43 | 0.18 |

## Field-goal check

`analysis/fg_wind/results.md` asks which wind number best predicts whether a field goal is made. Sample: nflfastR field-goal attempts 2014 to 2026 to date in outdoor and open-roof US games with an airport row, blocked kicks excluded (261 in all, 208 of them in these games); 7,439 kicks (1,950 games) have every wind measure. Logistic regression of make on distance (linear and squared) plus one wind measure, compared on the same kicks by log loss, AIC and 5-fold cross-validation that keeps whole games together; standard errors clustered by game. `numpy` and `pandas` only. The crosswind model uses the OpenStreetMap-derived `nfl_game_wind_components.csv` ((c) OpenStreetMap contributors, ODbL 1.0).

Result, plainly:

- Every wind measure lowers AIC slightly against distance alone (about 2 on the 7,439 kicks; 5 to 9 on the wider samples), but in the main sample's cross-validation the gamebook wind does not beat distance alone (0.33896 against 0.33893).
- The airport mean wind has the best AIC and cross-validated log loss in all three samples, but the differences between the measures are about 0.0002 log loss or less, so this sample cannot rank them.
- The crosswind coefficient is -0.192 per 10 mph (log-odds; 95% interval -0.360 to -0.024) and the along-field coefficient is -0.079 (-0.246 to 0.087); the intervals overlap.
- The play-by-play has no kick direction, so headwind and tailwind are not separated, and the airport station is 1.1 to 32.5 km from the stadium. Neither the airport nor the gamebook wind is a reading at the field.

## Validation

Details in `validation.md`. Summary of the 2026-12-03 run:

- **Against a second build from NOAA ISD** (regular-season outdoor games 2014–2024, 2,033 games in both): category agreement 99.1% (rain, snow, dry), precipitation correlation r = 0.996, median absolute difference 0.000 in. Seventeen games differ between rain and dry. Of the 15 games ISD calls rain and this build calls dry, 6 have a thunderstorm code (TS or VCTS) but no rain code, 8 have a rain report (-RA or -TSRA) time-stamped near the edge of the window, and 1 has no code within an hour either side; 2 games go the other way (this build rain, ISD dry). Both builds start from the same airport ASOS observations, so this checks the pipeline, not how well an airport represents the stadium.
- **Spot checks.** 2017-10-29 ATL at NYJ: 1.87 in, heavy rain (the ISD build: 1.90 in). 2024-10-06 DAL at PIT: 0.78 in with a thunderstorm code (ISD build: 0.91 in).
- **Versus nflverse.** Mean wind vs nflverse `wind`: r = 0.64 over 2,205 games (nflverse does not document where its game wind figure is measured). Mean temperature vs nflverse `temp`: r = 0.97.
- **Station reporting.** All 312 downloaded station-seasons returned at least 94% of the expected hourly reports (median 99.9%); none fell below 50%.
- **Meteostat against IEM at three US airports** (Newark, Buffalo, Seattle-Tacoma; 71 games of the 2023 and 2024 seasons, same window and rules): category agreement 88.7% exact (63 of 71) and 90.1% with light and heavy rain merged; precipitation r = 0.981 (median absolute difference 0.000 in); wind r = 0.972, median difference 0.02 mph; temperature median difference -0.17 F. Meteostat may fill gaps with model data and the legacy hourly files carry no source flag, so this is the evidence on how close the two sources are, at three US airports and not at the international stations.

## Limits

- The station is an airport 1.1 to 34.0 km from the stadium. A shower can hit the airport and miss the stadium, or the reverse.
- Precipitation comes from routine hourly reports, so a short shower between two reports can be missed (codes in special reports help for the rain and snow flags, not for the inches). IEM fills the hourly gauge value with 0.00 when a report has no precipitation group, so a gauge outage cannot be told apart from a dry hour.
- Gauges under-read snowfall; snow is identified from present-weather codes, not depth.
- The window is the scheduled kickoff plus 3.5 hours and is not adjusted for weather delays, overtime or long games.
- Open-roof games are treated as outdoor; the roof may have been open only because it was not raining.
- nflverse lists some neutral-site games (`location` = Neutral) under the home team's US stadium id although they were played abroad: eight such games (seven in 2025, one in 2026) were found by checking all 75 neutral-site games against a source, and `data/venue_overrides.csv` supplies the real venue (`venue_actual` column) so they get the weather of the venue where they were played, not a US airport's. The nflverse columns (`stadium_id`, `stadium`, `roof`, `surface`) are unchanged, so for those eight rows `roof` describes the venue nflverse lists; `roof_actual` is the roof used.
- International weather is from a single station per venue, 3.8 to 20.9 km away (17.2 km at most for the games with data, Tottenham; 20.9 km Melbourne), and is hourly: wind, temperature and gusts are the readings stamped on the hour, not averages over the hour. Precipitation is missing before 2021 or 2022 for most stations (table above). Meteostat may fill gaps with model data and its legacy hourly files cannot tell the two apart. Roof state at the game is known only where a source states it (see `data/venue_overrides.csv`); retractable venues without a source (Wembley partially) are treated as open.
- Meteostat's bulk files ended on 2026-03-10 when this was built, so the 2026 international games (Sept to Nov) have no weather (`international_no_data`).
- Field axis, crosswind and along-field wind (the OpenStreetMap-derived files) use volunteer-edited pitch outlines (the way id and edit date are in `stadium_orientation.csv`) and the airport wind direction; they are not a field-level wind. Ten venues (eight US, two non-US) have no axis (see "Field orientation").
- `category` can be `light_rain` with 0.000 in of precipitation, because one rain report or condition code is enough. Example: 2025_04_MIN_PIT (Croke Park) is `light_rain` from an hourly condition code at Dublin Airport with 0.000 in measured, while the Irish Times describes rain-free skies at the stadium. 69 of the 251 US `light_rain` games and 3 of the 6 international ones (2022_11_SF_ARI, 2024_07_NE_JAX, 2025_04_MIN_PIT) have 0.000 in.
- Observations, not forecasts.

## Rebuild

```
py -3.12 scripts/build.py      # about 40 minutes cold (about 630 IEM requests plus 181 Meteostat files, 2 s apart); instant from cache
py -3.12 scripts/orientation.py   # about 45 minutes cold (one Overpass request per venue, 5.5 s apart, retries on 502); instant from cache; --no-fetch uses the cache only
py -3.12 scripts/build.py         # run again after orientation.py so the field-axis columns fill
py -3.12 scripts/stadium_wind.py   # stadium_wind_summary.csv and stadium_crosswind_share.csv
py -3.12 analysis/fg_wind/fg_wind.py   # downloads nflfastR play-by-play (about 19 MB per season, cached in raw/pbp), writes analysis/fg_wind/results.md
py -3.12 scripts/validate.py [--isd game-precip.csv]
# add --no-intl to either script to skip the international (Meteostat) stage
```

`validate.py` writes the ISD comparison section only when run with `--isd <file>`; that file (a per-game precipitation build from NOAA ISD) is not in this repository, so without it that section is skipped. The committed `validation.md` is the 2026-12-03 run that included it. Python 3.12, pandas and numpy only. Raw responses are cached in `raw/` (not published).

## Credits and license

- Weather data, US: Iowa Environmental Mesonet ASOS archive (public domain; originates from NWS/FAA ASOS stations).
- Weather data, games abroad and the international climatology: [Meteostat](https://meteostat.net), CC BY 4.0. Source: Meteostat (https://meteostat.net), compiled from national weather services and other sources.
- Games, roof, kickoff times and the `nflverse_*` comparison columns: [nflverse](https://github.com/nflverse/nfldata), CC BY 4.0. Play-by-play for the field-goal test: [nflfastR via nflverse-data](https://github.com/nflverse/nflverse-data/releases/tag/pbp), CC BY 4.0.
- Field axis: (c) OpenStreetMap contributors, [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/); applies to exactly three files: `data/stadium_orientation.csv`, `data/nfl_game_wind_components.csv` and `data/stadium_crosswind_share.csv` (`ORIENTATION-LICENSE.md`). Everything else in `data/` is CC BY 4.0.
- Dataset: CC BY 4.0 with the credit line "Harrison Spielman, SmartProp.net; weather from Iowa Environmental Mesonet ASOS archive and Meteostat; games from nflverse" (`DATA-LICENSE.md`). Code: MIT (`LICENSE`).
- Author: Harrison Spielman, [SmartProp.net](https://smartprop.net/methodology/), info@smartprop.net. Related write-up: [NFL wind and player production](https://opensourcefootball.com/posts/2026-12-02-nfl-wind-and-player-production/) on Open Source Football. Related reading: [How Weather Affects NFL Games: Wind, Cold, Domes and Totals (2000-2025 Data)](https://statplaybook.com/nfl/nfl-weather-wind-cold-dome-scoring/), StatPlaybook. It uses the nflverse temp and wind fields only, and drops the PIT vs NYG 2016-12-04 71 mph reading that our station data shows as an entry error.
