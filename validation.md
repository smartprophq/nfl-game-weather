# Validation

Generated 2026-12-03 22:01 UTC by scripts/validate.py.

## 1. Coverage by season

| season | games | indoor | outdoor_computed | international_no_asos | meteostat_ok | meteostat_no_precip | roof_state_unknown | international_no_data | insufficient_obs | neutral_site_unmapped |
|---|---|---|---|---|---|---|---|---|---|---|
| 2014 | 267 | 64 | 200 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| 2015 | 267 | 62 | 202 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| 2016 | 267 | 67 | 196 | 0 | 0 | 3 | 0 | 1 | 0 | 0 |
| 2017 | 267 | 62 | 200 | 0 | 0 | 5 | 0 | 0 | 0 | 0 |
| 2018 | 267 | 65 | 199 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| 2019 | 267 | 61 | 201 | 0 | 0 | 5 | 0 | 0 | 0 | 0 |
| 2020 | 269 | 93 | 176 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2021 | 285 | 83 | 200 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| 2022 | 284 | 86 | 193 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| 2023 | 285 | 87 | 194 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| 2024 | 285 | 98 | 182 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| 2025 | 285 | 91 | 188 | 0 | 6 | 0 | 0 | 0 | 0 | 0 |
| 2026 | 179 | 53 | 118 | 0 | 0 | 0 | 0 | 8 | 0 | 0 |
| Total | 3474 | 972 | 2449 | 0 | 22 | 22 | 0 | 9 | 0 | 0 |

Neutral-site games (nflverse location = Neutral): 75, verified against a source 67, venue overridden 8 (data/venue_overrides.csv, all non-US; their weather is in section 6 where Meteostat has data).

Outdoor/open US games: 2449; computed 2449 (100.0%); used the fallback station: 5 (6 including 2017_11_NE_OAK, Azteca Stadium, Meteostat 76679).

Category counts (computed games): dry 2049, light_rain 251, heavy_rain 84, snow 65

Precipitation total missing (fewer than 2 hourly gauge values in the window): 0 of 2449 computed games.

Computed games by category and season:

| season | dry | heavy_rain | light_rain | snow | total |
|---|---|---|---|---|---|
| 2014 | 172 | 7 | 18 | 3 | 200 |
| 2015 | 171 | 8 | 19 | 4 | 202 |
| 2016 | 163 | 4 | 24 | 5 | 196 |
| 2017 | 169 | 5 | 20 | 6 | 200 |
| 2018 | 173 | 7 | 17 | 2 | 199 |
| 2019 | 170 | 10 | 18 | 3 | 201 |
| 2020 | 149 | 4 | 18 | 5 | 176 |
| 2021 | 170 | 9 | 14 | 7 | 200 |
| 2022 | 163 | 5 | 16 | 9 | 193 |
| 2023 | 154 | 11 | 25 | 4 | 194 |
| 2024 | 151 | 2 | 23 | 6 | 182 |
| 2025 | 154 | 5 | 19 | 10 | 188 |
| 2026 | 90 | 7 | 20 | 1 | 118 |

Games that used the fallback station:

| game_id | stadium_id | station_id | station_km | n_obs_routine |
|---|---|---|---|---|
| 2015_17_BAL_CIN | CIN00 | KLUK | 8.5 | 3 |
| 2017_11_NE_OAK | MEX00 | 76679 | 16.1 | 3 |
| 2019_04_JAX_DEN | DEN00 | KBKF | 23.4 | 3 |
| 2019_13_TB_JAX | JAX00 | KNIP | 10.6 | 3 |
| 2021_05_BUF_KC | KAN00 | KMCI | 34.0 | 3 |
| 2026_04_JAX_CIN | CIN00 | KLUK | 8.5 | 3 |

Computed games with no wind direction (calm or variable all window): 56; with a reported gust: 737 (30.1%).

Game types: REG 3330, WC 60, DIV 48, CON 24, SB 12

Station distance (km, computed games): median 14.1, min 1.1, max 34.0.

## 2. Comparison with the NOAA ISD precipitation build (regular-season outdoor games, 2014-2024)

ISD games with data: 2033; shared with this dataset's computed games: 2033 (of 2033 ISD games with data).

**Category agreement (rain = light + heavy): 99.1% (2014 of 2033).**

Confusion matrix (rows = ISD, columns = this dataset):

| category_isd | dry | rain | snow |
|---|---|---|---|
| dry | 1701 | 2 | 0 |
| other_precip | 1 | 0 | 0 |
| rain | 15 | 267 | 0 |
| snow | 0 | 1 | 46 |

Where both say rain (267 games), light/heavy split agrees on 98.9%.

One says rain and the other dry: 17 games (ISD rain / new dry: 15; ISD dry / new rain: 2).

Precip (in) on 2033 games with both values: Pearson r = 0.996, Spearman rho = 0.987, median |diff| = 0.000 in, mean |diff| = 0.001 in, median signed diff (new - ISD) = 0.000 in.

Restricted to games where either source has precip > 0 (247 games): r = 0.995, median |diff| = 0.003 in.

Ten largest precip differences:

| game_id | gameday | station | station_id | precip_in_isd | precip_in_new | diff | category_isd | category_new |
|---|---|---|---|---|---|---|---|---|
| 2023_13_CAR_TB | 2023-12-03 | 722110-12842 | KTPA | 0.482 | 0.31 | -0.172 | rain | heavy_rain |
| 2021_05_BUF_KC | 2021-10-10 | 724463-13988 | KMCI | 0.499 | 0.367 | -0.132 | rain | heavy_rain |
| 2024_05_DAL_PIT | 2024-10-06 | 725200-94823 | KPIT | 0.911 | 0.78 | -0.131 | rain | heavy_rain |
| 2021_02_BUF_MIA | 2021-09-19 | 722020-12839 | KMIA | 0.429 | 0.53 | 0.101 | rain | heavy_rain |
| 2020_08_ATL_CAR | 2020-10-29 | 723140-13881 | KCLT | 1.45 | 1.35 | -0.1 | rain | heavy_rain |
| 2021_02_DET_GB | 2021-09-20 | 726450-14898 | KGRB | 0.216 | 0.122 | -0.094 | rain | heavy_rain |
| 2015_11_DAL_MIA | 2015-11-22 | 722020-12839 | KMIA | 0.376 | 0.42 | 0.044 | rain | heavy_rain |
| 2016_13_SF_CHI | 2016-12-04 | 725340-14819 | KMDW | 0.226 | 0.27 | 0.044 | snow | snow |
| 2023_13_ARI_PIT | 2023-12-03 | 725200-94823 | KPIT | 0.264 | 0.225 | -0.039 | rain | heavy_rain |
| 2018_15_SEA_SF | 2018-12-16 | 724945-23293 | KSJC | 0.057 | 0.094 | 0.037 | rain | light_rain |

## 3. Spot checks

**2017-10-29 ATL at NYJ: ISD build 1.90 in, heavy rain**

| index | value |
|---|---|
| game_id | 2017_08_ATL_NYJ |
| gameday | 2017-10-29 |
| kickoff_utc | 2017-10-29T17:00Z |
| stadium | MetLife Stadium |
| station_id | KEWR |
| station_km | 16.6 |
| n_obs_routine | 3 |
| n_obs_total | 6 |
| temp_f_mean | 65.0 |
| wind_mph_mean | 11.1 |
| wind_dir_deg | 130 |
| gust_mph_max | 33.4 |
| precip_in | 1.865 |
| precip_trace | False |
| hours_with_precip | 4 |
| rain | True |
| thunder | False |
| category | heavy_rain |
| nflverse_wind | 5.0 |
| nflverse_temp | 63.0 |

**2024-10-06 DAL at PIT: ISD build 0.91 in (about 90-minute lightning delay)**

| index | value |
|---|---|
| game_id | 2024_05_DAL_PIT |
| gameday | 2024-10-06 |
| kickoff_utc | 2024-10-07T00:20Z |
| stadium | Acrisure Stadium |
| station_id | KPIT |
| station_km | 19.0 |
| n_obs_routine | 3 |
| n_obs_total | 5 |
| temp_f_mean | 68.3 |
| wind_mph_mean | 8.4 |
| wind_dir_deg | 299 |
| gust_mph_max | 29.9 |
| precip_in | 0.78 |
| precip_trace | False |
| hours_with_precip | 2 |
| rain | True |
| thunder | True |
| category | heavy_rain |
| nflverse_wind | 6.0 |
| nflverse_temp | 67.0 |

## 4. wind_mph_mean and temp_f_mean versus nflverse wind and temp

Wind, 2205 games with both values: r = 0.640, median diff (this dataset - nflverse) = 0.70 mph, median |diff| = 2.30 mph, mean diff = 0.83 mph.

Temperature, 2205 games with both values: r = 0.974, median diff = 0.30 F, median |diff| = 2.30 F.

Wind by season:

| season | games | r | median_diff |
|---|---|---|---|
| 2014 | 197 | 0.593 | 0.3 |
| 2015 | 198 | 0.667 | 0.5 |
| 2016 | 194 | 0.504 | 0.25 |
| 2017 | 195 | 0.697 | 0.6 |
| 2018 | 194 | 0.744 | 0.9 |
| 2019 | 191 | 0.773 | 0.7 |
| 2020 | 176 | 0.749 | 1.1 |
| 2021 | 189 | 0.602 | 0.4 |
| 2022 | 107 | 0.597 | 0.0 |
| 2023 | 158 | 0.52 | 0.2 |
| 2024 | 179 | 0.607 | 1.1 |
| 2025 | 185 | 0.705 | 1.1 |
| 2026 | 42 | 0.608 | 1.5 |

## 5. Station-seasons with fewer than 50% of expected routine reports

Station-seasons cached: 312.  Below 50%: 0.  Below 80%: 0.

## 6. International games (Meteostat hourly data)

Games with wind and temperature from Meteostat: 44, of which 22 also have a precipitation amount (ok_meteostat) and 22 do not (ok_meteostat_no_precip: the station has no precipitation values that year). Outdoor/open-roof international games with no Meteostat data (the bulk station files end in March 2026, so later games cannot be filled): 9. International games left blank because no venue could be matched: 0.

Category counts (Meteostat games with a category): dry 16, light_rain 6; blank (no precipitation amount): 22.

By venue:

| station_id | venue | games | station_km | precip_missing | dry | light_rain | heavy_rain | snow |
|---|---|---|---|---|---|---|---|---|
| 03672 | Wembley Stadium | 19 | 9.5 | 15 | 1 | 3 | 0 | 0 |
| 03772 | Twickenham Stadium | 3 | 8.1 | 3 | 0 | 0 | 0 | 0 |
| 03969 | Croke Park | 1 | 8.1 | 0 | 0 | 1 | 0 | 0 |
| 10381 | Olympiastadion | 1 | 6.7 | 0 | 1 | 0 | 0 | 0 |
| 10637 | Deutsche Bank Park | 1 | 3.8 | 0 | 1 | 0 | 0 | 0 |
| 10868 | Allianz Arena | 2 | 6.5 | 0 | 2 | 0 | 0 | 0 |
| 76679 | Azteca Stadium | 1 | 16.1 | 1 | 0 | 0 | 0 | 0 |
| 76680 | Azteca Stadium | 2 | 12.0 | 1 | 0 | 1 | 0 | 0 |
| EGLC0 | Tottenham Stadium | 12 | 17.2 | 2 | 9 | 1 | 0 | 0 |
| SBGR0 | Arena Corinthians | 2 | 12.5 | 0 | 2 | 0 | 0 | 0 |

Precipitation total missing (fewer than 2 hourly values in the window): 22 of 44. Gust reported (station-years that carry a gust series only): 12 of 12 games with a gust series; gust not available (station-year without a gust series): 32.

Station distance (km): median 9.5, min 3.8, max 17.2.

Wind versus nflverse wind on 32 games with both values: r = 0.624, median diff (this dataset - nflverse) = 0.55 mph.

Every Meteostat game:

| game_id | gameday | venue_actual | station_id | station_km | temp_f_mean | wind_mph_mean | gust_mph_max | precip_in | category |
|---|---|---|---|---|---|---|---|---|---|
| 2014_04_MIA_OAK | 2014-09-28 | Wembley Stadium | 03672 | 9.5 | 68.3 | 3.1 |  |  |  |
| 2014_08_DET_ATL | 2014-10-26 | Wembley Stadium | 03672 | 9.5 | 58.9 | 12.1 |  |  |  |
| 2014_10_DAL_JAX | 2014-11-09 | Wembley Stadium | 03672 | 9.5 | 46.6 | 3.5 |  |  |  |
| 2015_04_NYJ_MIA | 2015-10-04 | Wembley Stadium | 03672 | 9.5 | 62.1 | 6.7 |  |  |  |
| 2015_07_BUF_JAX | 2015-10-25 | Wembley Stadium | 03672 | 9.5 | 52.2 | 3.7 |  |  |  |
| 2015_08_DET_KC | 2015-11-01 | Wembley Stadium | 03672 | 9.5 | 52.8 | 2.8 |  |  |  |
| 2016_04_IND_JAX | 2016-10-02 | Wembley Stadium | 03672 | 9.5 | 59.3 | 7.5 |  |  |  |
| 2016_07_NYG_LA | 2016-10-23 | Twickenham Stadium | 03772 | 8.1 | 53.8 | 10.3 |  |  |  |
| 2016_08_WAS_CIN | 2016-10-30 | Wembley Stadium | 03672 | 9.5 | 52.6 | 4.7 |  |  |  |
| 2017_03_BAL_JAX | 2017-09-24 | Wembley Stadium | 03672 | 9.5 | 59.0 | 4.0 |  |  |  |
| 2017_04_NO_MIA | 2017-10-01 | Wembley Stadium | 03672 | 9.5 | 58.0 | 13.5 |  |  |  |
| 2017_07_ARI_LA | 2017-10-22 | Twickenham Stadium | 03772 | 8.1 | 51.6 | 11.2 |  |  |  |
| 2017_08_MIN_CLE | 2017-10-29 | Twickenham Stadium | 03772 | 8.1 | 39.7 | 3.4 |  |  |  |
| 2017_11_NE_OAK | 2017-11-19 | Azteca Stadium | 76679 | 16.1 | 62.6 | 15.3 |  |  |  |
| 2018_06_SEA_OAK | 2018-10-14 | Wembley Stadium | 03672 | 9.5 | 50.0 | 11.2 | 20.7 |  |  |
| 2018_07_TEN_LAC | 2018-10-21 | Wembley Stadium | 03672 | 9.5 | 48.4 | 10.4 | 17.3 |  |  |
| 2018_08_PHI_JAX | 2018-10-28 | Wembley Stadium | 03672 | 9.5 | 36.1 | 8.4 | 16.1 |  |  |
| 2019_05_CHI_OAK | 2019-10-06 | Tottenham Stadium | EGLC0 | 17.2 | 60.4 | 16.1 |  |  |  |
| 2019_06_CAR_TB | 2019-10-13 | Tottenham Stadium | EGLC0 | 17.2 | 62.2 | 15.8 |  |  |  |
| 2019_08_CIN_LA | 2019-10-27 | Wembley Stadium | 03672 | 9.5 | 42.4 | 2.2 | 8.1 |  |  |
| 2019_09_HOU_JAX | 2019-11-03 | Wembley Stadium | 03672 | 9.5 | 50.7 | 4.9 | 12.7 |  |  |
| 2019_11_KC_LAC | 2019-11-18 | Azteca Stadium | 76680 | 12.0 | 62.4 | 4.6 |  |  |  |
| 2021_05_NYJ_ATL | 2021-10-10 | Tottenham Stadium | EGLC0 | 17.2 | 63.5 | 7.5 |  | 0.0 | dry |
| 2021_06_MIA_JAX | 2021-10-17 | Tottenham Stadium | EGLC0 | 17.2 | 62.2 | 8.4 |  | 0.0 | dry |
| 2022_04_MIN_NO | 2022-10-02 | Tottenham Stadium | EGLC0 | 17.2 | 63.5 | 8.6 |  | 0.0 | dry |
| 2022_05_NYG_GB | 2022-10-09 | Tottenham Stadium | EGLC0 | 17.2 | 62.2 | 9.5 |  | 0.0 | dry |
| 2022_08_DEN_JAX | 2022-10-30 | Wembley Stadium | 03672 | 9.5 | 60.1 | 11.5 | 23.0 | 0.04 | light_rain |
| 2022_10_SEA_TB | 2022-11-13 | Allianz Arena | 10868 | 6.5 | 46.6 | 6.7 |  | 0.0 | dry |
| 2022_11_SF_ARI | 2022-11-21 | Azteca Stadium | 76680 | 12.0 | 57.1 | 5.7 |  | 0.0 | light_rain |
| 2023_04_ATL_JAX | 2023-10-01 | Wembley Stadium | 03672 | 9.5 | 70.7 | 8.4 | 18.4 | 0.0 | dry |
| 2023_05_JAX_BUF | 2023-10-08 | Tottenham Stadium | EGLC0 | 17.2 | 75.6 | 8.1 |  | 0.0 | dry |
| 2023_06_BAL_TEN | 2023-10-15 | Tottenham Stadium | EGLC0 | 17.2 | 50.4 | 7.2 |  | 0.0 | dry |
| 2023_10_IND_NE | 2023-11-12 | Deutsche Bank Park | 10637 | 3.8 | 43.5 | 2.8 | 9.3 | 0.0 | dry |
| 2024_01_GB_PHI | 2024-09-06 | Arena Corinthians | SBGR0 | 12.5 | 62.0 | 3.0 |  | 0.0 | dry |
| 2024_05_NYJ_MIN | 2024-10-06 | Tottenham Stadium | EGLC0 | 17.2 | 56.8 | 8.1 |  | 0.01 | light_rain |
| 2024_06_JAX_CHI | 2024-10-13 | Tottenham Stadium | EGLC0 | 17.2 | 51.4 | 3.8 |  | 0.0 | dry |
| 2024_07_NE_JAX | 2024-10-20 | Wembley Stadium | 03672 | 9.5 | 61.8 | 16.1 | 27.7 | 0.0 | light_rain |
| 2024_10_NYG_CAR | 2024-11-10 | Allianz Arena | 10868 | 6.5 | 40.3 | 3.7 |  | 0.0 | dry |
| 2025_01_KC_LAC | 2025-09-05 | Arena Corinthians | SBGR0 | 12.5 | 62.6 | 5.3 |  | 0.0 | dry |
| 2025_04_MIN_PIT | 2025-09-28 | Croke Park | 03969 | 8.1 | 57.6 | 7.3 | 11.5 | 0.0 | light_rain |
| 2025_05_MIN_CLE | 2025-10-05 | Tottenham Hotspur Stadium | EGLC0 | 17.2 | 61.2 | 14.6 |  | 0.0 | dry |
| 2025_06_DEN_NYJ | 2025-10-12 | Tottenham Hotspur Stadium | EGLC0 | 17.2 | 59.0 | 7.8 |  | 0.0 | dry |
| 2025_07_LA_JAX | 2025-10-19 | Wembley Stadium | 03672 | 9.5 | 58.1 | 11.3 | 20.7 | 0.04 | light_rain |
| 2025_10_ATL_IND | 2025-11-09 | Olympiastadion | 10381 | 6.7 | 45.6 | 2.5 | 6.9 | 0.0 | dry |

## 7. Cross-source check: Meteostat versus IEM at three US airports

Stations: KEWR (Meteostat 72502), KBUF (72528), KSEA (72793); games of the 2023 and 2024 seasons computed from IEM in this dataset (71 games), recomputed from Meteostat hourly rows with the same window and rules.

**Category agreement, exact (dry / light_rain / heavy_rain / snow): 88.7% (63 of 71). With light and heavy rain merged (dry / rain / snow): 90.1% (64 of 71).**

Confusion matrix (rows = IEM, columns = Meteostat):

| cat_iem | dry | heavy_rain | light_rain | snow |
|---|---|---|---|---|
| dry | 48 | 0 | 4 | 0 |
| heavy_rain | 0 | 4 | 0 | 0 |
| light_rain | 3 | 1 | 7 | 0 |
| snow | 0 | 0 | 0 | 4 |

Precipitation (in) on 71 games with both values: Pearson r = 0.981, median |diff| = 0.000 in, median signed diff (Meteostat - IEM) = 0.000 in. Restricted to the 17 games where either source has precipitation above 0: r = 0.974.

Wind (mph), 71 games: r = 0.972, median diff (Meteostat - IEM) = 0.02 mph, median |diff| = 0.55 mph.

Temperature (F): median diff = -0.17 F, median |diff| = 0.32 F.

By station:

| station | games | category_agree_exact | wind_median_diff_mph |
|---|---|---|---|
| KBUF | 20 | 90.0 | -0.42 |
| KEWR | 34 | 88.2 | 0.02 |
| KSEA | 17 | 88.2 | 0.4 |

Games where the category differs:

| game_id | station | cat_iem | cat_ms | p_iem | p_ms |
|---|---|---|---|---|---|
| 2023_01_DAL_NYG | KEWR | light_rain | dry | 0.0 | 0.0 |
| 2023_01_BUF_NYJ | KEWR | dry | light_rain | 0.0 | 0.0 |
| 2023_06_NYG_BUF | KBUF | dry | light_rain | 0.0 | 0.0 |
| 2023_10_WAS_SEA | KSEA | dry | light_rain | 0.0 | 0.014 |
| 2023_18_PHI_NYG | KEWR | light_rain | dry | 0.0 | 0.0 |
| 2024_04_DEN_NYJ | KEWR | light_rain | dry | 0.02 | 0.0 |
| 2024_08_BUF_SEA | KSEA | light_rain | heavy_rain | 0.042 | 0.12 |
| 2024_17_NYJ_BUF | KBUF | dry | light_rain | 0.0 | 0.008 |

Caveat on Meteostat: its data is documented as compiled from national weather services, METAR and SYNOP reports and other historical databases, and the current Meteostat documentation also lists model data among its sources (its newer hourly files carry a per-value source column). The legacy hourly bulk files used here (bulk.meteostat.net/v2) carry no such flag, so an hour filled from a model cannot be told apart from an observed hour, and it is not known how many such hours there are. The agreement figures above are the evidence on how close the two sources are; they are three US airports, not the international stations.

