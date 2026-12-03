# Data license

The dataset in `data/` is licensed under the Creative Commons Attribution 4.0 International license (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/, **except three OpenStreetMap-derived files, which are under the Open Database License (ODbL) 1.0, (c) OpenStreetMap contributors** (see `ORIENTATION-LICENSE.md`):

- `data/stadium_orientation.csv`
- `data/nfl_game_wind_components.csv`
- `data/stadium_crosswind_share.csv`

Everything else in `data/` is CC BY 4.0: `nfl_game_weather.csv` (which contains no OpenStreetMap-derived value), `stations.csv`, `stadium_wind_summary.csv`, `venues_international.csv`, `venue_overrides.csv`, `neutral_site_verification.csv`, `venue_climatology_international.csv`, `venue_climatology_us.csv`, `meteostat_station_year_coverage.csv`.

You may share and adapt the CC BY 4.0 files for any purpose, including commercially, as long as you give credit and indicate if you made changes.

## Credit line

> Harrison Spielman, SmartProp.net; weather from Iowa Environmental Mesonet ASOS archive and Meteostat; games from nflverse

## Upstream sources

| Data | Source | License |
|---|---|---|
| Hourly and special weather observations (temperature, wind, gusts, precipitation, present weather) | Iowa Environmental Mesonet (IEM) ASOS archive, https://mesonet.agron.iastate.edu/ , derived from NWS/FAA ASOS stations | Public domain ("may be used freely by anyone for any lawful purpose" per the IEM data disclaimer) |
| Hourly weather for games played outside the US and the international climatology (temperature, wind, gusts, precipitation, condition codes) | [Meteostat](https://meteostat.net) hourly bulk files, https://bulk.meteostat.net/ , compiled by Meteostat from national weather services and other sources; values converted to mph, F and inches | CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), credit Meteostat |
| Field axis and wind components (`stadium_orientation.csv`, `nfl_game_wind_components.csv`, `stadium_crosswind_share.csv`) | OpenStreetMap `leisure=pitch` outlines via the Overpass API, https://www.openstreetmap.org/copyright | ODbL 1.0 (https://opendatacommons.org/licenses/odbl/1-0/), credit "(c) OpenStreetMap contributors" |
| Play-by-play for the field-goal test (`analysis/fg_wind/`; the files themselves are not published) | nflfastR via nflverse-data, https://github.com/nflverse/nflverse-data/releases/tag/pbp | CC BY 4.0 |
| Schedule, kickoff time, roof, surface, stadium, recorded wind and temperature (`nflverse_wind`, `nflverse_temp`) | nflverse `nfldata` `games.csv`, https://github.com/nflverse/nfldata | CC BY 4.0 |

The code in `scripts/` is licensed separately under the MIT License (see `LICENSE`).
