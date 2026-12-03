# License for the OpenStreetMap-derived files

Three files in `data/` contain values derived from OpenStreetMap pitch outlines:

- `data/stadium_orientation.csv` (`field_axis_deg`, `osm_way_id`, `osm_last_edit`, pitch size and related columns)
- `data/nfl_game_wind_components.csv` (`field_axis_deg`, `crosswind_mph`, `along_field_mph` per game, computed from the axis and the airport wind)
- `data/stadium_crosswind_share.csv` (`median_crosswind_share` per stadium, computed from the same)

**(c) OpenStreetMap contributors. These three files are made available under the Open Database License (ODbL) 1.0: https://opendatacommons.org/licenses/odbl/1-0/**

Underlying map data: https://www.openstreetmap.org/copyright

## Scope

- The ODbL applies to those three files only. If you redistribute them, or a database built from them, keep this attribution and offer the result under the ODbL.
- Everything else in this repository is CC BY 4.0 (see `DATA-LICENSE.md`). In particular `data/nfl_game_weather.csv` and `data/stadium_wind_summary.csv` contain no OpenStreetMap-derived value; join the ODbL files to them on `game_id` or `stadium_id` if you want the field axis.
- The analysis in `analysis/fg_wind/` uses the crosswind file for one model; its `results.md` credits OpenStreetMap.

## How the values were made

For each venue, one Overpass API query (UA `research-client`, one request per venue) returned closed ways tagged `leisure=pitch` within 400 m of the stadium point. A pitch of 3,500 to 12,000 square metres whose centre is within 100 m of the stadium point was chosen (one tagged `american_football` first, then the one closest to the stadium point); a pitch farther than 100 m is not used (so a practice field beside a stadium is not mistaken for it), and pitches tagged cricket, baseball, softball, athletics or Australian football are skipped. The axis is the long side of the minimum-area rotated rectangle around the outline, in degrees clockwise from true north, 0 to 179.9 (a line, not a direction: the two end zones are not distinguished). The script is `scripts/orientation.py`.
