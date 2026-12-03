r"""Per-stadium comparison of the airport mean wind and the nflverse (gamebook) wind -> data/stadium_wind_summary.csv,
and the share of the airport wind that blows across the field -> data/stadium_crosswind_share.csv.

Run:  py -3.12 -I scripts/stadium_wind.py        (after build.py)

US outdoor or open-roof stadiums, games with weather_status = ok and both wind values.  Neither number is a field-level measurement:
the airport value is the mean of hourly ASOS reports in the game window; the nflverse value is the gamebook wind via Pro Football Reference.
stadium_wind_summary.csv contains no OpenStreetMap-derived value (CC BY 4.0); stadium_crosswind_share.csv does (ODbL 1.0, see ORIENTATION-LICENSE.md).
"""
import os
import sys

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    d = pd.read_csv(os.path.join(ROOT, "data", "nfl_game_weather.csv"))
    wc = pd.read_csv(os.path.join(ROOT, "data", "nfl_game_wind_components.csv"))[["game_id", "crosswind_mph"]]
    d = d[d.weather_status == "ok"].dropna(subset=["wind_mph_mean", "nflverse_wind"]).merge(wc, on="game_id", how="left")
    st = pd.read_csv(os.path.join(ROOT, "data", "stations.csv"))[["stadium_id", "stadium", "station_id", "station_km"]]
    rows, share = [], []
    for r in st.itertuples():
        x = d[d.stadium_id == r.stadium_id]
        if not len(x):
            continue
        cs = (x.crosswind_mph / x.wind_mph_mean.where(x.wind_mph_mean > 0)).dropna()
        a, g = x.wind_mph_mean, x.nflverse_wind
        rows.append({"stadium_id": r.stadium_id, "stadium": r.stadium, "station_id": r.station_id, "station_km": r.station_km,
                     "n_games": len(x), "airport_median_mph": round(float(a.median()), 1),
                     "gamebook_median_mph": round(float(g.median()), 1),
                     "ratio_of_medians_gamebook_to_airport": round(float(g.median() / a.median()), 2) if a.median() > 0 else np.nan,
                     "pearson_r": round(float(a.corr(g)), 3) if len(x) > 2 else np.nan,
                     "share_gamebook_above_airport": round(float((g > a).mean()), 3)})
        share.append({"stadium_id": r.stadium_id, "stadium": r.stadium,
                      "median_crosswind_share": round(float(cs.median()), 3) if len(cs) else np.nan,
                      "n_games_with_crosswind": len(cs)})
    out = pd.DataFrame(rows).sort_values("ratio_of_medians_gamebook_to_airport")
    out.to_csv(os.path.join(ROOT, "data", "stadium_wind_summary.csv"), index=False, lineterminator="\n")
    pd.DataFrame(share).set_index("stadium_id").loc[out.stadium_id].reset_index().to_csv(
        os.path.join(ROOT, "data", "stadium_crosswind_share.csv"), index=False, lineterminator="\n")
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
