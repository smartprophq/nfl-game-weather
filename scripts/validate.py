r"""Validate data/nfl_game_weather.csv and write validation.md.

Run:  py -3.12 -I scripts/validate.py [--isd PATH_TO_game-precip.csv]

The ISD comparison is optional: it needs a per-game precipitation file built from NOAA ISD (columns game_id, category,
precip_in); without it that section is skipped.  The other checks use only this repository's own files.
"""
import glob
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ISD = None


def md(df, index=True):
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for row in d.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    INTL = "--no-intl" not in sys.argv
    isd_path = DEFAULT_ISD
    if "--isd" in sys.argv:
        isd_path = sys.argv[sys.argv.index("--isd") + 1]
    df = pd.read_csv(os.path.join(ROOT, "data", "nfl_game_weather.csv"))
    for c in ("n_obs_routine", "n_obs_total", "hours_with_precip", "wind_dir_deg"):
        df[c] = df[c].astype("Int64")
    out = ["# Validation", "", "Generated %s UTC by scripts/validate.py." % datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), ""]

    # ---- 1. coverage by season
    out += ["## 1. Coverage by season", ""]
    cov = df.groupby("season").apply(lambda d: pd.Series({
        "games": len(d), "indoor": (d.weather_status == "indoor").sum(),
        "outdoor_computed": (d.weather_status == "ok").sum(),
        "international_no_asos": (d.weather_status == "international_no_asos").sum(),
        "meteostat_ok": (d.weather_status == "ok_meteostat").sum(),
        "meteostat_no_precip": (d.weather_status == "ok_meteostat_no_precip").sum(),
        "roof_state_unknown": (d.weather_status == "roof_state_unknown").sum(),
        "international_no_data": (d.weather_status == "international_no_data").sum(),
        "insufficient_obs": (d.weather_status == "insufficient_obs").sum(),
        "neutral_site_unmapped": (d.weather_status == "neutral_site_unmapped").sum()}), include_groups=False).astype(int)
    cov.loc["Total"] = cov.sum()
    out += [md(cov), ""]
    vp = os.path.join(ROOT, "data", "neutral_site_verification.csv")
    if os.path.exists(vp):
        nv = pd.read_csv(vp)
        out += ["Neutral-site games (nflverse location = Neutral): %d, verified against a source %d, venue overridden %d (data/venue_overrides.csv, all non-US; their weather is in section 6 where Meteostat has data)." % (len(nv), (nv.check == "verified").sum(), (nv.check == "OVERRIDE").sum()), ""]
    fbm = df.used_fallback.fillna(False).astype(bool)
    n_iem_fb = int((fbm & df.weather_status.isin(["ok", "insufficient_obs"])).sum())
    fb_other = df[fbm & ~df.weather_status.isin(["ok", "insufficient_obs"])]
    fb_txt = "%d" % n_iem_fb
    if len(fb_other):
        fb_txt += " (%d including %s)" % (n_iem_fb + len(fb_other), ", ".join(
            "%s, %s, Meteostat %s" % (r.game_id, r.venue_actual, r.station_id) for r in fb_other.itertuples()))
    out += ["Outdoor/open US games: %d; computed %d (%.1f%%); used the fallback station: %s.\n" % (
        (df.weather_status.isin(["ok", "insufficient_obs"])).sum(), (df.weather_status == "ok").sum(),
        100 * (df.weather_status == "ok").sum() / max(1, df.weather_status.isin(["ok", "insufficient_obs"]).sum()),
        fb_txt)]
    ok = df[df.weather_status == "ok"]
    out += ["Category counts (computed games): " + ", ".join("%s %d" % (k, v) for k, v in ok.category.value_counts().items()), ""]
    out += ["Precipitation total missing (fewer than 2 hourly gauge values in the window): %d of %d computed games." % (
        ok.precip_in.isna().sum(), len(ok)), ""]
    cs = ok.groupby(["season", "category"]).size().unstack(fill_value=0)
    cs["total"] = cs.sum(axis=1)
    out += ["Computed games by category and season:", "", md(cs), ""]
    fb = df[df.used_fallback.fillna(False).astype(bool)][["game_id", "stadium_id", "station_id", "station_km", "n_obs_routine"]]
    if len(fb):
        out += ["Games that used the fallback station:", "", md(fb, index=False), ""]
    out += ["Computed games with no wind direction (calm or variable all window): %d; with a reported gust: %d (%.1f%%)." % (ok.wind_dir_deg.isna().sum(), ok.gust_reported.sum(), 100 * ok.gust_reported.mean()), ""]
    out += ["Game types: " + ", ".join("%s %d" % (k, v) for k, v in df.game_type.value_counts().items()), ""]
    out += ["Station distance (km, computed games): median %.1f, min %.1f, max %.1f." % (
        ok.station_km.median(), ok.station_km.min(), ok.station_km.max()), ""]
    insuff = df[df.weather_status == "insufficient_obs"][["game_id", "stadium_id", "station_id", "n_obs_routine", "n_obs_total"]]
    if len(insuff):
        out += ["Games with insufficient observations:", "", md(insuff, index=False), ""]

    # ---- 2. versus ISD
    out += ["## 2. Comparison with the NOAA ISD precipitation build (regular-season outdoor games, 2014-2024)", ""]
    if isd_path and os.path.exists(isd_path):
        isd = pd.read_csv(isd_path)
        isd = isd[isd.season <= 2024]
        m = isd.merge(ok[["game_id", "category", "precip_in", "station_id"]],
                      on="game_id", suffixes=("_isd", "_new"))
        both = m[m.category_isd != "no_data"].copy()
        out += ["ISD games with data: %d; shared with this dataset's computed games: %d (of %d ISD games with data)." % (
            (isd.category != "no_data").sum(), len(both), (isd.category != "no_data").sum()), ""]
        both["new_cat"] = both.category_new.replace({"light_rain": "rain", "heavy_rain": "rain", "other": "other_precip"})
        agree = (both.category_isd == both.new_cat).mean() * 100
        out += ["**Category agreement (rain = light + heavy): %.1f%% (%d of %d).**" % (
            agree, (both.category_isd == both.new_cat).sum(), len(both)), "",
            "Confusion matrix (rows = ISD, columns = this dataset):", "",
            md(pd.crosstab(both.category_isd, both.new_cat)), ""]
        # light/heavy agreement where both rain
        br = both[(both.category_isd == "rain") & (both.new_cat == "rain")]
        isd_lh = np.where(br.precip_in_isd >= 0.10, "heavy", "light")
        new_lh = np.where(br.category_new == "heavy_rain", "heavy", "light")
        out += ["Where both say rain (%d games), light/heavy split agrees on %.1f%%." % (len(br), 100 * (isd_lh == new_lh).mean()), ""]
        rd = int(((both.category_isd == "rain") & (both.new_cat == "dry")).sum())
        dr = int(((both.category_isd == "dry") & (both.new_cat == "rain")).sum())
        out += ["One says rain and the other dry: %d games (ISD rain / new dry: %d; ISD dry / new rain: %d)." % (rd + dr, rd, dr), ""]
        pp = both.dropna(subset=["precip_in_isd", "precip_in_new"]).copy()
        pp["diff"] = pp.precip_in_new - pp.precip_in_isd
        out += ["Precip (in) on %d games with both values: Pearson r = %.3f, Spearman rho = %.3f, median |diff| = %.3f in, mean |diff| = %.3f in, "
                "median signed diff (new - ISD) = %.3f in." % (
                    len(pp), pp.precip_in_isd.corr(pp.precip_in_new), pp.precip_in_isd.rank().corr(pp.precip_in_new.rank()),
                    pp["diff"].abs().median(), pp["diff"].abs().mean(), pp["diff"].median()), ""]
        wet = pp[(pp.precip_in_isd > 0) | (pp.precip_in_new > 0)]
        out += ["Restricted to games where either source has precip > 0 (%d games): r = %.3f, median |diff| = %.3f in." % (
            len(wet), wet.precip_in_isd.corr(wet.precip_in_new), wet["diff"].abs().median()), ""]
        top = pp.reindex(pp["diff"].abs().sort_values(ascending=False).index).head(10)[
            ["game_id", "gameday", "station", "station_id", "precip_in_isd", "precip_in_new", "diff", "category_isd", "category_new"]]
        top = top.round(3)
        out += ["Ten largest precip differences:", "", md(top, index=False), ""]
    else:
        out += ["No ISD comparison file supplied (--isd); section skipped.", ""]

    # ---- 3. spot checks
    out += ["## 3. Spot checks", ""]
    cols = ["game_id", "gameday", "kickoff_utc", "stadium", "station_id", "station_km", "n_obs_routine", "n_obs_total", "temp_f_mean",
            "wind_mph_mean", "wind_dir_deg", "gust_mph_max", "precip_in", "precip_trace", "hours_with_precip", "rain", "thunder",
            "category", "nflverse_wind", "nflverse_temp"]
    for gid, note in (("2017_08_ATL_NYJ", "2017-10-29 ATL at NYJ: ISD build 1.90 in, heavy rain"),
                      ("2024_05_DAL_PIT", "2024-10-06 DAL at PIT: ISD build 0.91 in (about 90-minute lightning delay)")):
        r = df[df.game_id == gid]
        out += ["**%s**" % note, ""]
        if len(r):
            out += [md(pd.DataFrame({"value": {c: ("" if pd.isna(r.iloc[0][c]) else r.iloc[0][c]) for c in cols}}), index=True), ""]
        else:
            out += ["(game_id %s not found)" % gid, ""]

    # ---- 4. wind vs nflverse
    out += ["## 4. wind_mph_mean and temp_f_mean versus nflverse wind and temp", ""]
    w = ok.dropna(subset=["wind_mph_mean", "nflverse_wind"])
    d = w.wind_mph_mean - w.nflverse_wind
    out += ["Wind, %d games with both values: r = %.3f, median diff (this dataset - nflverse) = %.2f mph, median |diff| = %.2f mph, "
            "mean diff = %.2f mph." % (len(w), w.wind_mph_mean.corr(w.nflverse_wind), d.median(), d.abs().median(), d.mean()), ""]
    t = ok.dropna(subset=["temp_f_mean", "nflverse_temp"])
    dt = t.temp_f_mean - t.nflverse_temp
    out += ["Temperature, %d games with both values: r = %.3f, median diff = %.2f F, median |diff| = %.2f F." % (
        len(t), t.temp_f_mean.corr(t.nflverse_temp), dt.median(), dt.abs().median()), ""]
    by = ok.dropna(subset=["wind_mph_mean", "nflverse_wind"]).groupby("season").apply(
        lambda x: pd.Series({"games": len(x), "r": round(x.wind_mph_mean.corr(x.nflverse_wind), 3),
                             "median_diff": round((x.wind_mph_mean - x.nflverse_wind).median(), 2)}), include_groups=False).astype({"games": int})
    out += ["Wind by season:", "", md(by), ""]

    # ---- 5. station-season routine coverage
    out += ["## 5. Station-seasons with fewer than 50% of expected routine reports", ""]
    rows = []
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    for p in sorted(glob.glob(os.path.join(ROOT, "raw", "asos", "*_routine.csv"))):
        icao, season = os.path.basename(p).split("_")[:2]
        season = int(season)
        d = pd.read_csv(p, usecols=["valid"], parse_dates=["valid"])
        start = datetime(season, 8, 25)
        end = datetime(2026, 12, 4) if season == 2026 else datetime(season + 1, 2, 21)
        end = min(end, now)
        expected = (end - start).total_seconds() / 3600
        got = d.valid.dt.floor("h").nunique()
        rows.append({"station": icao, "season": season, "routine_hours": got, "expected": int(expected), "pct": round(100 * got / expected, 1)})
    q = pd.DataFrame(rows)
    low = q[q.pct < 50]
    out += ["Station-seasons cached: %d.  Below 50%%: %d.  Below 80%%: %d." % (len(q), len(low), (q.pct < 80).sum()), ""]
    if len(low):
        out += [md(low, index=False), ""]
    mid = q[(q.pct >= 50) & (q.pct < 80)]
    if len(mid):
        out += ["Between 50% and 80%:", "", md(mid, index=False), ""]
    # which computed games rely on a station-season below 50%
    if len(low):
        lowset = {(r.station, int(r.season)) for r in low.itertuples()}
        n_aff = int(sum(1 for r in ok.itertuples() if (r.station_id, r.season) in lowset))
        out += ["Computed games that rely on a station-season below 50%%: %d." % n_aff, ""]

    # ---- 6. international games (Meteostat) -- skipped with --no-intl
    if INTL:
        out += ["## 6. International games (Meteostat hourly data)", ""]
        ms = df[df.weather_status.isin(["ok_meteostat", "ok_meteostat_no_precip", "roof_state_unknown"])]
        nd = df[df.weather_status == "international_no_data"]
        na = df[df.weather_status == "international_no_asos"]
        out += ["Games with wind and temperature from Meteostat: %d, of which %d also have a precipitation amount (ok_meteostat) and %d do not (ok_meteostat_no_precip: the station has no precipitation values that year). Outdoor/open-roof international games with no Meteostat data (the bulk station files end in March 2026, so later games cannot be filled): %d. "
                "International games left blank because no venue could be matched: %d." % (len(ms), (ms.weather_status == "ok_meteostat").sum(), (ms.weather_status == "ok_meteostat_no_precip").sum(), len(nd), len(na)), ""]
        if len(ms):
            out += ["Category counts (Meteostat games with a category): " + ", ".join("%s %d" % (k, v) for k, v in ms.category.value_counts().items()) + "; blank (no precipitation amount): %d." % ms.category.isna().sum(), ""]
            byv = ms.groupby("station_id").agg(venue=("venue_actual", "first"), games=("game_id", "size"),
                                                  station_km=("station_km", "first"), precip_missing=("precip_in", lambda s: s.isna().sum()), dry=("category", lambda s: (s == "dry").sum()),
                                                  light_rain=("category", lambda s: (s == "light_rain").sum()),
                                                  heavy_rain=("category", lambda s: (s == "heavy_rain").sum()),
                                                  snow=("category", lambda s: (s == "snow").sum()))
            out += ["By venue:", "", md(byv), ""]
            out += ["Precipitation total missing (fewer than 2 hourly values in the window): %d of %d. Gust reported (station-years that carry a gust series only): %d of %d games with a gust series; "
                    "gust not available (station-year without a gust series): %d." % (
                        ms.precip_in.isna().sum(), len(ms), ms.gust_reported.fillna(False).astype(bool).sum(), ms.gust_reported.notna().sum(),
                        ms.gust_reported.isna().sum()), ""]
            out += ["Station distance (km): median %.1f, min %.1f, max %.1f." % (ms.station_km.median(), ms.station_km.min(), ms.station_km.max()), ""]
            wm = ms.dropna(subset=["wind_mph_mean", "nflverse_wind"])
            if len(wm) > 2:
                dd = wm.wind_mph_mean - wm.nflverse_wind
                out += ["Wind versus nflverse wind on %d games with both values: r = %.3f, median diff (this dataset - nflverse) = %.2f mph." % (
                    len(wm), wm.wind_mph_mean.corr(wm.nflverse_wind), dd.median()), ""]
            lst = ms[["game_id", "gameday", "venue_actual", "station_id", "station_km", "temp_f_mean", "wind_mph_mean", "gust_mph_max",
                      "precip_in", "category"]].round(2)
            out += ["Every Meteostat game:", "", md(lst, index=False), ""]

        # ---- 7. cross-source check, US stations
        out += ["## 7. Cross-source check: Meteostat versus IEM at three US airports", ""]
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import build
        xc = build.XCHECK
        base = df[(df.weather_status == "ok") & df.station_id.isin(xc) & df.season.isin((2023, 2024)) & (df.used_fallback == False)]  # noqa: E712
        recs = []
        for r in base.itertuples():
            ko = pd.Timestamp(r.kickoff_utc[:-1])
            res = build.compute_game_ms(ko, xc[r.station_id])
            if res is None or res["n_obs_routine"] < 3:
                continue
            recs.append({"game_id": r.game_id, "station": r.station_id, "cat_iem": r.category, "cat_ms": build.classify(res),
                         "p_iem": r.precip_in, "p_ms": res["precip_in"], "w_iem": r.wind_mph_mean, "w_ms": res["wind_mph_mean"],
                         "t_iem": r.temp_f_mean, "t_ms": res["temp_f_mean"], "g_iem": r.gust_mph_max, "g_ms": res["gust_mph_max"]})
        if recs:
            x = pd.DataFrame(recs)
            rn = {"light_rain": "rain", "heavy_rain": "rain"}
            x["a"], x["b"] = x.cat_iem.replace(rn), x.cat_ms.replace(rn)
            out += ["Stations: KEWR (Meteostat 72502), KBUF (72528), KSEA (72793); games of the 2023 and 2024 seasons computed from IEM in this dataset "
                    "(%d games), recomputed from Meteostat hourly rows with the same window and rules." % len(x), ""]
            out += ["**Category agreement, exact (dry / light_rain / heavy_rain / snow): %.1f%% (%d of %d). With light and heavy rain merged (dry / rain / snow): %.1f%% (%d of %d).**" % (
                100 * (x.cat_iem == x.cat_ms).mean(), (x.cat_iem == x.cat_ms).sum(), len(x), 100 * (x.a == x.b).mean(), (x.a == x.b).sum(), len(x)), ""]
            out += ["Confusion matrix (rows = IEM, columns = Meteostat):", "", md(pd.crosstab(x.cat_iem, x.cat_ms)), ""]
            pp = x.dropna(subset=["p_iem", "p_ms"])
            wetp = pp[(pp.p_iem > 0) | (pp.p_ms > 0)]
            out += ["Precipitation (in) on %d games with both values: Pearson r = %.3f, median |diff| = %.3f in, median signed diff (Meteostat - IEM) = %.3f in. "
                    "Restricted to the %d games where either source has precipitation above 0: r = %.3f." % (
                        len(pp), pp.p_iem.corr(pp.p_ms), (pp.p_ms - pp.p_iem).abs().median(), (pp.p_ms - pp.p_iem).median(), len(wetp),
                        wetp.p_iem.corr(wetp.p_ms) if len(wetp) > 2 else float("nan")), ""]
            wd = x.w_ms - x.w_iem
            out += ["Wind (mph), %d games: r = %.3f, median diff (Meteostat - IEM) = %.2f mph, median |diff| = %.2f mph." % (
                len(x), x.w_iem.corr(x.w_ms), wd.median(), wd.abs().median()), ""]
            td = x.t_ms - x.t_iem
            out += ["Temperature (F): median diff = %.2f F, median |diff| = %.2f F." % (td.median(), td.abs().median()), ""]
            gg = x.dropna(subset=["g_iem", "g_ms"])
            if len(gg) > 2:
                out += ["Gust max (mph), %d games where both report a gust (IEM only reports a gust when the criteria are met, so this is conditional): r = %.3f, median diff = %.2f mph." % (
                    len(gg), gg.g_iem.corr(gg.g_ms), (gg.g_ms - gg.g_iem).median()), ""]
            per = x.groupby("station").apply(lambda d: pd.Series({
                "games": len(d), "category_agree_exact": round(100 * (d.cat_iem == d.cat_ms).mean(), 1),
                "wind_median_diff_mph": round((d.w_ms - d.w_iem).median(), 2)}), include_groups=False).astype({"games": int})
            out += ["By station:", "", md(per), ""]
            dis = x[x.cat_iem != x.cat_ms][["game_id", "station", "cat_iem", "cat_ms", "p_iem", "p_ms"]].round(3)
            if len(dis):
                out += ["Games where the category differs:", "", md(dis, index=False), ""]
        out += ["Caveat on Meteostat: its data is documented as compiled from national weather services, METAR and SYNOP reports "
                "and other historical databases, and the current Meteostat documentation also lists model data among its sources (its newer hourly files carry a per-value source column). "
                "The legacy hourly bulk files used here (bulk.meteostat.net/v2) carry no such flag, so an hour filled from a model cannot be told apart from an observed hour, and it is not known how many such hours there are. "
                "The agreement figures above are the evidence on how close the two sources are; they are three US airports, not the international stations.", ""]

    open(os.path.join(ROOT, "validation.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
