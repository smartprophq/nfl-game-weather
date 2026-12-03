r"""Build the NFL game-weather dataset (precipitation, gusts, wind direction) from IEM ASOS + nflverse games.

Run from anywhere:   py -3.12 -I scripts/build.py            (fetch what is missing, then build)
                     py -3.12 -I scripts/build.py --no-fetch (build from the cache only)

Needs: Python 3.12, pandas, numpy, stdlib.  Raw responses are cached under raw/ (gitignored, not published), so a rerun
only downloads what is not cached.  Requests are sequential with a >= 2 s pause, retry once on error.

Sources
  games    https://github.com/nflverse/nfldata/raw/master/data/games.csv  (CC BY 4.0)
  weather  Iowa Environmental Mesonet ASOS archive, https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py
           (public domain; from NWS/FAA ASOS)
  intl     Meteostat hourly bulk files for games outside the US, https://bulk.meteostat.net/v2/hourly/{year}/{station}.csv.gz
           (CC BY 4.0, https://meteostat.net); switch the stage off with --no-intl
Rules are written out in DATA_DICTIONARY.md.
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from io import StringIO
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "raw")
OUT = os.path.join(ROOT, "data")
UA = "research-client"
PAUSE_S = 2.2            # minimum pause between IEM requests (spec: >= 2 s)
ASOS_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
META_URL = "https://mesonet.agron.iastate.edu/api/1/station/{id}.json"
GAMES_URL = "https://github.com/nflverse/nfldata/raw/master/data/games.csv"
FIELDS = ["tmpf", "sknt", "drct", "gust", "p01i", "wxcodes"]
KT_TO_MPH = 1.15078
WIN_H = 3.5                                     # kickoff to kickoff + 3 h 30 m
FIRST_SEASON, LAST_COMPLETE_SEASON, PARTIAL_SEASON = 2014, 2025, 2026
INTL_ON = "--no-intl" not in sys.argv      # international (Meteostat) stage; --no-intl reproduces the IEM-only build
CUTOFF_ET = pd.Timestamp("2026-12-03 00:00", tz="America/New_York")   # 2026 games kicking off before this are included
INDOOR_ROOFS = {"dome", "closed"}
# Venues outside the US/Canada ASOS network: weather left blank (outdoor/open ones only; domes are "indoor").
INTL = {"FRA00", "GER00", "LON00", "LON01", "LON02", "MEX00", "SAO00", "RIO00", "MEL00", "PAR00", "MAD01", "MUN01"}

# stadium_id: (lat, lon, primary ICAO, fallback ICAO).  Primary = nearest well-instrumented major-airport ASOS;
# fallback is used only when the primary has < 3 routine reports in a game window.
STADIUMS = {
    'ATL97': (33.7554, -84.401, 'KATL', 'KFTY'),
    'BAL00': (39.278, -76.6227, 'KBWI', 'KDMH'),
    'BOS00': (42.0909, -71.2643, 'KOWD', 'KBOS'),
    'BUF00': (42.7738, -78.787, 'KBUF', 'KIAG'),
    'CAR00': (35.2258, -80.8528, 'KCLT', 'KJQF'),
    'CHI98': (41.8623, -87.6167, 'KMDW', 'KORD'),
    'CIN00': (39.0955, -84.5161, 'KCVG', 'KLUK'),
    'CLE00': (41.5061, -81.6995, 'KCLE', 'KBKL'),
    'DAL00': (32.7473, -97.0945, 'KDFW', 'KGPM'),
    'DEN00': (39.7439, -105.0201, 'KDEN', 'KBKF'),
    'GNB00': (44.5013, -88.0622, 'KGRB', 'KATW'),
    'HOU00': (29.6847, -95.4107, 'KHOU', 'KEFD'),
    'IND00': (39.7601, -86.1639, 'KIND', 'KEYE'),
    'JAX00': (30.3239, -81.6373, 'KJAX', 'KNIP'),
    'KAN00': (39.0489, -94.4839, 'KMKC', 'KMCI'),
    'LAX97': (33.8644, -118.2611, 'KLGB', 'KLAX'),
    'LAX99': (34.0141, -118.2879, 'KCQT', 'KLAX'),
    'MIA00': (25.958, -80.2389, 'KMIA', 'KFLL'),
    'MIN98': (44.9765, -93.2245, 'KMSP', 'KSTP'),
    'NAS00': (36.1665, -86.7713, 'KBNA', 'KMQY'),
    'NYC01': (40.8135, -74.0745, 'KEWR', 'KTEB'),
    'OAK00': (37.7516, -122.2005, 'KOAK', 'KHWD'),
    'PHI00': (39.9008, -75.1675, 'KPHL', 'KPNE'),
    'PHO00': (33.5276, -112.2626, 'KPHX', 'KLUF'),
    'PIT00': (40.4468, -80.0158, 'KPIT', 'KAGC'),
    'SDG00': (32.7831, -117.1196, 'KSAN', 'KMYF'),
    'SEA00': (47.5952, -122.3316, 'KSEA', 'KBFI'),
    'SFO01': (37.403, -121.97, 'KSJC', 'KNUQ'),
    'TAM00': (27.9759, -82.5033, 'KTPA', 'KMCF'),
    'WAS00': (38.9076, -76.8645, 'KDCA', 'KADW'),
}

RAIN_CH, SNOW_CH, OTHER_CH = {"RA", "DZ", "UP"}, {"SN", "SG"}, {"PL", "GR", "GS", "IC"}


# --------------------------------------------------------------------------------------------------- fetching
class FetchError(RuntimeError):
    pass


_last_req = [0.0]
_req_log = []


def _log(row):
    _req_log.append(row)
    p = os.path.join(RAW, "request_log.csv")
    new = not os.path.exists(p)
    with open(p, "a", encoding="utf-8") as f:
        if new:
            f.write("utc_time,kind,key,attempt,status,bytes,rows,seconds\n")
        f.write(",".join(str(x) for x in row) + "\n")


def http_get(url, kind, key, expect_header=None):
    """Sequential GET with >= PAUSE_S between requests; retry once; raises FetchError after the retry."""
    last_err = None
    for attempt in (1, 2):
        wait = PAUSE_S - (time.time() - _last_req[0])
        if wait > 0:
            time.sleep(wait)
        t0 = time.time()
        status, body = None, b""
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=180) as r:
                status, body = r.status, r.read()
            if expect_header and not body.decode("utf-8", "replace").startswith(expect_header):
                raise FetchError("unexpected body: " + body[:200].decode("utf-8", "replace"))
            rows = max(0, body.count(b"\n") - 1) if expect_header else ""
            _last_req[0] = time.time()
            _log([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), kind, key, attempt, status, len(body), rows,
                  round(time.time() - t0, 2)])
            return body
        except urllib.error.HTTPError as e:
            status, last_err = e.code, "HTTP %s" % e.code
        except Exception as e:  # noqa: BLE001
            last_err = "%s: %s" % (type(e).__name__, e)
        _last_req[0] = time.time()
        _log([datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), kind, key, attempt, status or "ERR", len(body), "",
              round(time.time() - t0, 2)])
        time.sleep(5)
    raise FetchError("%s %s failed after retry: %s" % (kind, key, last_err))


def season_range(season):
    """(start, end) dates of the request for a season: Aug 25 -> Feb 21 next year (2026: through Dec 4)."""
    if season >= PARTIAL_SEASON:
        return datetime(season, 8, 25), datetime(2026, 12, 4)
    return datetime(season, 8, 25), datetime(season + 1, 2, 21)


def asos_path(icao, season, kind):
    return os.path.join(RAW, "asos", "%s_%d_%s.csv" % (icao, season, kind))


def fetch_station_season(icao, season):
    """Two cached files per station-season: routine (report_type=3) and special (report_type=4) reports."""
    s, e = season_range(season)
    for kind, rtype in (("routine", 3), ("special", 4)):
        p = asos_path(icao, season, kind)
        if os.path.exists(p) and os.path.getsize(p) > 0:
            continue
        q = [("station", icao[1:])] + [("data", f) for f in FIELDS] + [
            ("year1", s.year), ("month1", s.month), ("day1", s.day), ("year2", e.year), ("month2", e.month), ("day2", e.day),
            ("tz", "Etc/UTC"), ("format", "onlycomma"), ("latlon", "no"), ("missing", "M"), ("trace", "T"),
            ("report_type", rtype)]
        body = http_get(ASOS_URL + "?" + urllib.parse.urlencode(q), "asos_" + kind, "%s_%d" % (icao, season),
                        expect_header="station,valid")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)


def fetch_meta(icaos):
    """IEM station metadata (name, lat, lon) for each ICAO, cached in raw/station_meta.json."""
    p = os.path.join(RAW, "station_meta.json")
    meta = json.load(open(p)) if os.path.exists(p) else {}
    for icao in sorted(set(icaos) - set(meta)):
        body = http_get(META_URL.format(id=icao[1:]), "meta", icao)
        rows = json.loads(body)["data"]
        asos = [r for r in rows if str(r.get("network", "")).endswith("_ASOS")]
        r = (asos or rows)[0]
        meta[icao] = {"name": r["name"], "lat": r["latitude"], "lon": r["longitude"], "network": r["network"],
                      "archive_end": r.get("archive_end")}
        json.dump(meta, open(p, "w"), indent=1)
    return meta


def load_games():
    p = os.path.join(RAW, "games.csv")
    if not os.path.exists(p):
        os.makedirs(RAW, exist_ok=True)
        open(p, "wb").write(http_get(GAMES_URL, "games", "nflverse games.csv"))
    g = pd.read_csv(p)
    g = g[(g.season >= FIRST_SEASON)].copy()
    et = ZoneInfo("America/New_York")
    ko = [pd.Timestamp("%s %s" % (d, t if isinstance(t, str) and ":" in t else "13:00"), tz=et)
          for d, t in zip(g.gameday, g.gametime)]
    g["ko_et"] = ko
    g["kickoff"] = [k.tz_convert("UTC").tz_localize(None) for k in ko]
    g = g[(g.season <= LAST_COMPLETE_SEASON) | ((g.season == PARTIAL_SEASON) & (g.ko_et < CUTOFF_ET))].copy()
    g["season_complete"] = g.season <= LAST_COMPLETE_SEASON
    return g.sort_values(["kickoff", "game_id"]).reset_index(drop=True)


# --------------------------------------------------------------------------------------------------- parsing
_cache = {}


def load_obs(icao, season, kind):
    key = (icao, season, kind)
    if key in _cache:
        return _cache[key]
    p = asos_path(icao, season, kind)
    d = None
    if os.path.exists(p):
        d = pd.read_csv(p, dtype=str, keep_default_na=False)
        d["valid"] = pd.to_datetime(d["valid"])
        for c in ("tmpf", "sknt", "drct", "gust"):
            d[c] = pd.to_numeric(d[c].replace("M", np.nan), errors="coerce")
        d["trace"] = d["p01i"].eq("T")
        d["p01"] = pd.to_numeric(d["p01i"].replace({"M": np.nan, "T": "0"}), errors="coerce")
        d["wxcodes"] = d["wxcodes"].replace("M", "")
        d = d.sort_values("valid").reset_index(drop=True)
    _cache[key] = d
    return d


def decode_wx(s):
    """-> (rain, snow, other, thunder) for one observation's wxcodes string.  Vicinity (VC...) tokens are ignored;
    blowing/drifting snow (BL..., DR...) is not precipitation on its own."""
    rain = snow = other = thunder = False
    for tok in str(s).split():
        t = tok.lstrip("+-")
        if t.startswith("VC") or t.startswith("BL") or t.startswith("DR"):
            continue
        chunks = [t[i:i + 2] for i in range(0, len(t), 2)]
        if "TS" in chunks:
            thunder = True
        if RAIN_CH & set(chunks):
            rain = True
        if SNOW_CH & set(chunks):
            snow = True
        if OTHER_CH & set(chunks):
            other = True
    return rain, snow, other, thunder


def hours(ts):
    return ts.value / 3.6e12


def compute_game(ko, icao, season):
    """Weather for one game at one station.  ko = naive UTC Timestamp.  Returns dict, or None if no data file."""
    R, S = load_obs(icao, season, "routine"), load_obs(icao, season, "special")
    if R is None or S is None:
        return None
    end = ko + pd.Timedelta(hours=WIN_H)
    rw = R[(R.valid >= ko) & (R.valid <= end)]
    sw = S[(S.valid >= ko) & (S.valid <= end)]
    res = {"n_obs_routine": len(rw), "n_obs_total": len(rw) + len(sw)}
    if len(rw) < 3:
        return res
    # --- precipitation: routine hourly reports, hour-ending bins, weighted by overlap with the window
    k, e = hours(ko), hours(end)
    near = R[(R.valid >= ko - pd.Timedelta(hours=2)) & (R.valid <= end + pd.Timedelta(hours=2))]
    bins, trace_bins = {}, set()
    for t, v, tr in zip(near.valid, near.p01, near.trace):
        E = math.ceil(hours(t) - 1e-9)
        if not np.isnan(v):
            bins[E] = max(bins.get(E, 0.0), v)
            if tr:
                trace_bins.add(E)
    inches, n_bins, wet = 0.0, 0, set()
    trace = False
    for E, v in bins.items():
        ov = max(0.0, min(E, e) - max(E - 1, k))
        if ov > 0:
            n_bins += 1
            inches += v * ov
            if v > 0:
                wet.add(E)
            if E in trace_bins:
                trace = True
    res["n_p01_bins"] = n_bins
    # --- present weather: routine + specials in the window
    rain = snow = other = thunder = False
    for t, w in list(zip(rw.valid, rw.wxcodes)) + list(zip(sw.valid, sw.wxcodes)):
        a, b, c, d = decode_wx(w)
        rain |= a
        snow |= b
        other |= c
        thunder |= d
        if a or b or c:
            wet.add(math.ceil(hours(t) - 1e-9))
    # --- temperature, wind, gusts
    tmean = rw.tmpf.mean()
    spd = rw.sknt.mean() * KT_TO_MPH if rw.sknt.notna().any() else np.nan
    dd = rw[rw.sknt.notna() & rw.drct.notna() & (rw.sknt > 0)]
    wdir = np.nan
    if len(dd):
        u = (dd.sknt * np.sin(np.radians(dd.drct))).sum()
        v = (dd.sknt * np.cos(np.radians(dd.drct))).sum()
        if math.hypot(u, v) > 1e-9:
            wdir = (math.degrees(math.atan2(u, v)) % 360.0)
    gmax = pd.concat([rw.gust, sw.gust]).max()
    res.update({
        "temp_f_mean": tmean, "wind_mph_mean": spd, "wind_dir_deg": wdir,
        "gust_mph_max": gmax * KT_TO_MPH if not np.isnan(gmax) else np.nan, "gust_reported": bool(not np.isnan(gmax)),
        "precip_in": inches if n_bins >= 2 else np.nan, "precip_trace": bool(trace),
        "hours_with_precip": len(wet), "rain": rain, "snow": snow, "thunder": thunder, "other_code": other})
    return res


def classify(r):
    if r.get("no_precip_info"):        # Meteostat window with neither a precipitation amount nor condition codes
        return np.nan
    inches, tf = r.get("precip_in"), r.get("temp_f_mean")
    has = inches is not None and not (isinstance(inches, float) and np.isnan(inches))
    if r["snow"]:
        return "snow"
    if r["rain"]:
        return "light_rain" if (not has or inches < 0.10) else "heavy_rain"
    if has and inches > 0 and not r["other_code"]:
        if not np.isnan(tf) and tf <= 34:
            return "snow"
        return "light_rain" if inches < 0.10 else "heavy_rain"
    if r["other_code"] or (has and inches > 0):
        return "other"
    return "dry"


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(a))


# --------------------------------------------------------------------------------------------------- international (Meteostat)
# Venues outside the US have no IEM/ASOS precipitation amount (non-US METARs carry none), so hourly data from Meteostat
# (bulk station files, CC BY 4.0, https://bulk.meteostat.net/v2/hourly/{year}/{station}.csv.gz) is used for them.
# key: (venue, city, country, lat, lon, local tz, Wikipedia page (coordinates + infobox roof field), infobox roof, Meteostat station id)
WIKI = "https://en.wikipedia.org/wiki/"
VENUES = {
    "wembley": ("Wembley Stadium", "London", "GB", 51.5556, -0.2794, "Europe/London", WIKI + "Wembley_Stadium", "Partially retractable", "03672"),
    "twickenham": ("Twickenham Stadium", "London", "GB", 51.45583333, -0.34138889, "Europe/London", WIKI + "Twickenham_Stadium", "not stated", "03772"),
    "tottenham": ("Tottenham Hotspur Stadium", "London", "GB", 51.6044, -0.0664, "Europe/London", WIKI + "Tottenham_Hotspur_Stadium", "not stated", "EGLC0"),
    "allianz": ("Allianz Arena", "Munich", "DE", 48.218775, 11.62475278, "Europe/Berlin", WIKI + "Allianz_Arena", "not stated", "10868"),
    "frankfurt": ("Deutsche Bank Park", "Frankfurt", "DE", 50.068056, 8.645806, "Europe/Berlin", WIKI + "Waldstadion_(Frankfurt)", "Retractable", "10637"),
    "berlin": ("Olympiastadion", "Berlin", "DE", 52.51472222, 13.23944444, "Europe/Berlin", WIKI + "Olympiastadion_(Berlin)", "not stated", "10381"),
    "croke": ("Croke Park", "Dublin", "IE", 53.3608, -6.2511, "Europe/Dublin", WIKI + "Croke_Park", "not stated", "03969"),
    "bernabeu": ("Santiago Bernabeu", "Madrid", "ES", 40.45306, -3.68835, "Europe/Madrid", WIKI + "Bernab%C3%A9u_(stadium)", "Retractable", "08223"),
    "corinthians": ("Arena Corinthians", "Sao Paulo", "BR", -23.54527778, -46.47416667, "America/Sao_Paulo", WIKI + "Arena_Corinthians", "not stated", "SBGR0"),
    "azteca": ("Estadio Azteca (Estadio Banorte)", "Mexico City", "MX", 19.303, -99.1505, "America/Mexico_City", WIKI + "Estadio_Azteca", "not stated", "76680"),
    "maracana": ("Maracana Stadium", "Rio de Janeiro", "BR", -22.9122, -43.2303, "America/Sao_Paulo", WIKI + "Maracan%C3%A3_Stadium", "not stated", "83755"),
    "mcg": ("Melbourne Cricket Ground", "Melbourne", "AU", -37.82, 144.98333333, "Australia/Melbourne", WIKI + "Melbourne_Cricket_Ground", "not stated", "94866"),
    "sdf": ("Stade de France", "Saint-Denis (Paris)", "FR", 48.9244, 2.36, "Europe/Paris", WIKI + "Stade_de_France", "not stated", "07150"),
}
# key: (roof description, source URL, roof state at the NFL games).  Sources were read 2026-12-03; see data/venue_overrides.csv for the per-game roof_actual.
CBS = "https://www.cbsnews.com/boston/news/watch-unique-retractable-roof-frankfurt-colts-patriots-deutsche-bank-park/"
VENUE_ROOF = {
    "wembley": ("Roof sections over the east and west ends can be partially opened; pitch not covered", WIKI + "Wembley_Stadium", "not in data (treated as open: the pitch is uncovered)"),
    "twickenham": ("not stated in the sources checked", WIKI + "Twickenham_Stadium", "not in data (nflverse: outdoors)"),
    "tottenham": ("Retractable pitch, no closable roof stated", WIKI + "Tottenham_Hotspur_Stadium", "not in data (nflverse: outdoors)"),
    "allianz": ("Fixed partial roof over all seats; pitch open, roof cannot close", WIKI + "Allianz_Arena", "open (no closable roof)"),
    "frankfurt": ("Retractable membrane roof that folds into the scoreboard", CBS, "2023_09_MIA_KC closed; 2023_10_IND_NE open (CBS Boston, 2023-11-12)"),
    "berlin": ("Roof over the seats, no closable roof stated", WIKI + "Olympiastadion_(Berlin)", "not in data (treated as open)"),
    "croke": ("Roofs on top of the Cusack, Hogan and Davin stands; no source says the pitch is covered or that a roof closes (newsteelconstruction.com, Skyline walkway)", "https://www.newsteelconstruction.com/wp/high-level-walkway-installed-at-croke-park", "not in data (treated as open: no source says the pitch is covered; reported rain-free and sunny)"),
    "bernabeu": ("Retractable roof", "https://www.palmbeachpost.com/story/sports/nfl/dolphins/2025/11/16/miami-dolphins-madrid-washington-commanders-weather-report/87290386007/",
                 "2025_11_WAS_MIA closed (NFL ordered it closed); 2026_09_CIN_ATL closed (AP recap)"),
    "corinthians": ("Roof over the stands, no closable roof stated", WIKI + "Arena_Corinthians", "not in data (treated as open)"),
    "azteca": ("not stated in the sources checked", WIKI + "Estadio_Azteca", "not in data (nflverse: outdoors)"),
    "maracana": ("not stated in the sources checked", WIKI + "Maracan%C3%A3_Stadium", "not in data (nflverse: open)"),
    "mcg": ("Open-air, no roof over the playing area", "https://nflschedules.com/stadiums/melbourne-cricket-ground/", "open (secondary source)"),
    "sdf": ("Fixed canopy over the stands, pitch open to the sky", "https://meetstadium.com/stadiums/stade-de-france/", "open (no closable roof)"),
}
STADIUM_ID_VENUE = {"LON00": "wembley", "LON01": "twickenham", "LON02": "tottenham", "GER00": "allianz", "MUN01": "allianz",
                    "FRA00": "frankfurt", "MEX00": "azteca", "SAO00": "corinthians", "RIO00": "maracana", "MEL00": "mcg",
                    "PAR00": "sdf", "MAD01": "bernabeu"}
OVERRIDE_VENUE = {"deutsche bank park": "frankfurt", "melbourne cricket ground": "mcg", "stade de france": "sdf", "allianz arena": "allianz",
                  "arena corinthians": "corinthians", "croke park": "croke", "tottenham hotspur stadium": "tottenham",
                  "wembley stadium": "wembley", "olympiastadion": "berlin", "santiago bernabeu": "bernabeu"}
MS_NAMES = ["date", "hour", "temp", "dwpt", "rhum", "prcp", "snow", "wdir", "wspd", "wpgt", "pres", "tsun", "coco"]
KMH_TO_MPH = 1 / 1.609344
# Meteostat condition codes (https://meteostat.net/docs/formats): 7-9 light/rain/heavy rain, 10-11 freezing rain, 17-18 rain showers
MS_RAIN, MS_SNOW, MS_OTHER, MS_THUNDER = {7, 8, 9, 10, 11, 17, 18}, {14, 15, 16, 21, 22}, {12, 13, 19, 20, 24}, {25, 26, 27}
# a venue whose primary Meteostat station has fewer than 3 hourly rows in a game window falls back to this station (same idea as the US fallback)
MS_FALLBACK = {"azteca": "76679"}      # 76680 reports only every 3 hours before 2018; 76679 is the airport (MMMX), 16.1 km away
MS_LAST_DATA = pd.Timestamp("2026-03-10")        # the bulk station files stop being updated here (hourly inventory end)
_ms_cache = {}


def ms_path(sid, year):
    return os.path.join(RAW, "meteostat", "%s_%d.csv.gz" % (sid, year))


def fetch_ms(sid, year):
    p = ms_path(sid, year)
    if os.path.exists(p) and os.path.getsize(p) > 0:
        return
    body = http_get("https://bulk.meteostat.net/v2/hourly/%d/%s.csv.gz" % (year, sid), "meteostat", "%s_%d" % (sid, year))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(body)


def load_ms(sid, year):
    """Hourly Meteostat rows (UTC).  Row hour h holds precipitation for the hour ENDING at h:00 (checked against IEM, see
    validation.md); wind, temperature and gust are the value stamped h:00.  None if the file is missing."""
    key = (sid, year)
    if key not in _ms_cache:
        p = ms_path(sid, year)
        d = None
        if os.path.exists(p) and os.path.getsize(p) > 100:
            d = pd.read_csv(p, header=None, names=MS_NAMES)
            d["t"] = pd.to_datetime(d["date"]) + pd.to_timedelta(d["hour"], unit="h")
            d = d.sort_values("t").reset_index(drop=True)
        _ms_cache[key] = d
    return _ms_cache[key]


def ms_frame(sid, years):
    parts = [load_ms(sid, y) for y in sorted(years)]
    parts = [p for p in parts if p is not None]
    return pd.concat(parts, ignore_index=True) if parts else None


def season_gust_share(sid, season):
    """Share of hourly rows with a gust value from September 1 of `season` to the end of February of the next year
    (the NFL season window).  NaN if there are no rows.  Gusts are filled for a game only when this is at least 0.5."""
    d = ms_frame(sid, {season, season + 1})
    if d is None:
        return np.nan
    d = d[(d.t >= pd.Timestamp(season, 9, 1)) & (d.t < pd.Timestamp(season + 1, 3, 1))]
    return float(d.wpgt.notna().mean()) if len(d) else np.nan


def compute_game_ms(ko, sid):
    """Same window rules as compute_game(), on Meteostat hourly rows.  Returns dict or None (no file for that year)."""
    end = ko + pd.Timedelta(hours=WIN_H)
    d = ms_frame(sid, {ko.year, end.year})
    if d is None:
        return None
    w = d[(d.t >= ko) & (d.t <= end)]
    res = {"n_obs_routine": int(w.wspd.notna().sum()), "n_obs_total": int(w.wspd.notna().sum())}
    if res["n_obs_routine"] < 3:
        return res
    k, e = hours(ko), hours(end)
    near = d[(d.t > ko) & (d.t < end + pd.Timedelta(hours=1)) & d.prcp.notna()]
    inches, n_bins, wet = 0.0, 0, set()
    for t, v in zip(near.t, near.prcp):
        E = hours(t)
        ov = max(0.0, min(E, e) - max(E - 1, k))
        if ov > 0:
            n_bins += 1
            inches += (v / 25.4) * ov
            if v > 0:
                wet.add(E)
    # condition codes (coco) are only trusted when at least 3 of every 4 hourly rows in the window carry one
    codes_ok = bool(w.coco.notna().sum() >= 0.75 * res["n_obs_routine"])
    codes = set(int(c) for c in w.coco.dropna()) if codes_ok else set()
    rain, snow, other, thunder = bool(codes & MS_RAIN), bool(codes & MS_SNOW), bool(codes & MS_OTHER), bool(codes & MS_THUNDER)
    for t, c in zip(w.t, w.coco):
        if codes_ok and not np.isnan(c) and int(c) in (MS_RAIN | MS_SNOW | MS_OTHER):
            wet.add(hours(t))
    sp = w.wspd * KMH_TO_MPH
    dd = w[w.wspd.notna() & w.wdir.notna() & (w.wspd > 0)]
    wdir = np.nan
    if len(dd):
        u = (dd.wspd * np.sin(np.radians(dd.wdir))).sum()
        v = (dd.wspd * np.cos(np.radians(dd.wdir))).sum()
        if math.hypot(u, v) > 1e-9:
            wdir = math.degrees(math.atan2(u, v)) % 360.0
    year_cov = season_gust_share(sid, ko.year if ko.month >= 9 else ko.year - 1)      # does this station report gusts in this season window?
    gmax = w.wpgt.max()
    has_gust_series = bool(year_cov >= 0.5)
    res.update({
        "temp_f_mean": w.temp.mean() * 9 / 5 + 32 if w.temp.notna().any() else np.nan,
        "wind_mph_mean": sp.mean(), "wind_dir_deg": wdir,
        "gust_mph_max": gmax * KMH_TO_MPH if (has_gust_series and not np.isnan(gmax)) else np.nan,
        "gust_reported": (bool(not np.isnan(gmax)) if has_gust_series else pd.NA),
        "precip_in": inches if n_bins >= 2 else np.nan, "precip_trace": pd.NA,
        "hours_with_precip": len(wet) if (codes_ok or n_bins >= 2) else pd.NA, "rain": rain, "snow": snow, "thunder": thunder,
        "other_code": other, "codes_ok": codes_ok, "no_precip_info": bool(not codes_ok and n_bins < 2)})
    return res


def venue_key(r):
    """Meteostat venue for a game: nflverse stadium_id, or the override venue name."""
    if r.stadium_id in STADIUM_ID_VENUE and r.ov != "intl":
        return STADIUM_ID_VENUE[r.stadium_id]
    return OVERRIDE_VENUE.get(str(r.venue_actual).strip().lower())


def ms_station_meta():
    p = os.path.join(RAW, "meteostat_stations_lite.json.gz")
    if not os.path.exists(p):
        open(p, "wb").write(http_get("https://bulk.meteostat.net/v2/stations/lite.json.gz", "meteostat", "stations lite"))
    import gzip
    return {x["id"]: x for x in json.load(gzip.open(p))}


def write_venues(g, ms_meta, df):
    rows = []
    for key, (name, city, cc, lat, lon, tz, url, roof, sid) in VENUES.items():
        st = ms_meta[sid]
        sub = g[g.apply(lambda r: venue_key(r) == key, axis=1)]
        got = df[df.game_id.isin(sub.game_id) & (df.weather_status == "ok_meteostat")]
        d_all = [load_ms(sid, y) for y in range(2014, 2026)]
        d_all = [x for x in d_all if x is not None]
        d_all = pd.concat(d_all) if d_all else pd.DataFrame(columns=MS_NAMES)
        d_all = d_all[d_all.t.dt.month.isin([9, 10, 11, 12]) & (d_all.t.dt.year <= 2025)]
        yrs = lambda c: ";".join(str(y) for y, s in d_all.groupby(d_all.t.dt.year)[c] if s.notna().mean() >= 0.5)      # noqa: E731
        rows.append({
            "venue_key": key, "venue": name, "city": city, "country": cc, "lat": lat, "lon": lon, "local_tz": tz,
            "source_url": url, "roof_infobox_wikipedia": roof,
            "roof_description": VENUE_ROOF[key][0], "roof_source_url": VENUE_ROOF[key][1],
            "roof_state_at_nfl_games": VENUE_ROOF[key][2],
            "nflverse_roof_values": ";".join(sorted(set(sub.roof))) if len(sub) else "",
            "roof_actual_values": ";".join(sorted(set(sub.roof_actual))) if len(sub) else "",
            "meteostat_station_id": sid, "station_name": st["name"]["en"], "station_icao": st["identifiers"].get("icao") or "",
            "station_lat": st["location"]["latitude"], "station_lon": st["location"]["longitude"],
            "station_km": round(haversine_km(lat, lon, st["location"]["latitude"], st["location"]["longitude"]), 1),
            "nfl_games_in_data": len(sub), "seasons_with_games": ";".join(str(s) for s in sorted(set(sub.season))),
            "games_weather_filled": len(got),
            "fallback_station_id": MS_FALLBACK.get(key, ""),
            "years_with_wind_2014_2025": yrs("wspd"), "years_with_precip_2014_2025": yrs("prcp"), "years_with_gust_2014_2025": ";".join(str(y) for y in range(2014, 2026) if season_gust_share(sid, y) >= 0.5),
            "precip_share_sep_dec_2014_2025": round(float(d_all.prcp.notna().mean()), 3) if len(d_all) else np.nan,
            "gust_share_sep_dec_2014_2025": round(float(d_all.wpgt.notna().mean()), 3) if len(d_all) else np.nan})
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "venues_international.csv"), index=False, lineterminator="\n")


XCHECK = {"KEWR": "72502", "KBUF": "72528", "KSEA": "72793"}     # cross-source check stations (IEM id -> Meteostat id)
XCHECK_YEARS = (2023, 2024, 2025)      # 2025 for January 2025 playoff games of the 2024 season
CLIM_YEARS = range(2014, 2026)
CLIM_FIRST_H, CLIM_LAST_H = 13, 21          # local clock stamps; precipitation (hour-ending) uses 14..21 = the 13:00-21:00 span
US_TZ = {"ATL97": "America/New_York", "BAL00": "America/New_York", "BOS00": "America/New_York", "BUF00": "America/New_York",
         "CAR00": "America/New_York", "CHI98": "America/Chicago", "CIN00": "America/New_York", "CLE00": "America/New_York",
         "DAL00": "America/Chicago", "DEN00": "America/Denver", "GNB00": "America/Chicago", "HOU00": "America/Chicago",
         "IND00": "America/Indiana/Indianapolis", "JAX00": "America/New_York", "KAN00": "America/Chicago",
         "LAX97": "America/Los_Angeles", "LAX99": "America/Los_Angeles", "MIA00": "America/New_York", "MIN98": "America/Chicago",
         "NAS00": "America/Chicago", "NYC01": "America/New_York", "OAK00": "America/Los_Angeles", "PHI00": "America/New_York",
         "PHO00": "America/Phoenix", "PIT00": "America/New_York", "SDG00": "America/Los_Angeles", "SEA00": "America/Los_Angeles",
         "SFO01": "America/Los_Angeles", "TAM00": "America/New_York", "WAS00": "America/New_York"}


def fetch_ms_extra():
    """Station-years for the climatology (every venue station, 2014-2025) and the cross-source check (2023-2024)."""
    todo = [(v[8], y) for v in VENUES.values() for y in CLIM_YEARS] + [(s, y) for s in XCHECK.values() for y in XCHECK_YEARS]
    todo = [t for t in dict.fromkeys(todo) if not (os.path.exists(ms_path(*t)) and os.path.getsize(ms_path(*t)) > 0)]
    print("meteostat extra station-years to fetch:", len(todo), flush=True)
    for i, (sid, y) in enumerate(todo):
        try:
            fetch_ms(sid, y)
        except FetchError as e:
            print("  not available:", e, flush=True)
        if i % 20 == 0:
            print("  extra fetched %d/%d" % (i, len(todo)), flush=True)


def _dir_from(speed, deg):
    """Speed-weighted vector-mean direction the wind blows from (degrees), NaN if no usable pairs."""
    m = speed.notna() & deg.notna() & (speed > 0)
    if not m.any():
        return np.nan
    u, v = (speed[m] * np.sin(np.radians(deg[m]))).sum(), (speed[m] * np.cos(np.radians(deg[m]))).sum()
    return math.degrees(math.atan2(u, v)) % 360.0 if math.hypot(u, v) > 1e-9 else np.nan


def _clim_rows(d, label, months, rain_threshold_label):
    """d: columns local (tz-aware local timestamps stamped on the hour), wind_mph, gust_mph, temp_f, dir, prcp_in,
    prcp_mm (NaN allowed).  One output row per month."""
    rows = []
    for mth in months:
        sub = d[d.local.dt.month == mth]
        inst = sub[(sub.local.dt.hour >= CLIM_FIRST_H) & (sub.local.dt.hour <= CLIM_LAST_H)]
        pr = sub[(sub.local.dt.hour > CLIM_FIRST_H) & (sub.local.dt.hour <= CLIM_LAST_H) & sub.prcp_mm.notna()]
        w = inst.wind_mph.dropna()
        gu = inst.gust_mph.dropna()
        rows.append(dict(label, month=mth, hours_sampled=len(w), rain_hours_sampled=len(pr),
                         rain_hour_share=round(float((pr.prcp_mm >= rain_threshold_label).mean()), 4) if len(pr) else np.nan,
                         rain_hour_share_ge_0p01in=round(float((pr.prcp_mm >= 0.254).mean()), 4) if len(pr) else np.nan,
                         wind_mph_mean=round(float(w.mean()), 1) if len(w) else np.nan,
                         wind_mph_p90=round(float(np.percentile(w, 90)), 1) if len(w) else np.nan,
                         gust_nonnull_share=round(len(gu) / len(w), 3) if len(w) else np.nan,
                         gust_mph_mean=round(float(gu.mean()), 1) if len(gu) else np.nan,
                         gust_mph_p90=round(float(np.percentile(gu, 90)), 1) if len(gu) else np.nan,
                         temp_f_mean=round(float(inst.temp_f.mean()), 1) if inst.temp_f.notna().any() else np.nan,
                         prevailing_wind_from_deg=round(_dir_from(inst.wind_mph, inst.dir), 0)))
    return rows


def write_climatology_international():
    rows = []
    for key, (name, city, cc, lat, lon, tz, url, roof, sid) in VENUES.items():
        parts = [load_ms(sid, y) for y in CLIM_YEARS]
        parts = [p for p in parts if p is not None]
        if not parts:
            continue
        d = pd.concat(parts, ignore_index=True)
        d["local"] = d.t.dt.tz_localize("UTC").dt.tz_convert(tz)
        d["yr"] = d.local.dt.year
        sd = d[d.local.dt.month.isin([9, 10, 11, 12])]
        full = [y for y, n in sd.groupby("yr").size().items() if n >= 0.8 * 2928]       # hourly resolution only (not 3-hourly synop years)
        d, sd = d[d.yr.isin(full)], sd[sd.yr.isin(full)]
        share = lambda c: ";".join(str(y) for y in full if sd[sd.yr == y][c].notna().mean() >= 0.5)      # noqa: E731
        d = d.assign(wind_mph=d.wspd * KMH_TO_MPH, gust_mph=d.wpgt * KMH_TO_MPH, temp_f=d.temp * 9 / 5 + 32, dir=d.wdir,
                     prcp_mm=d.prcp)
        label = {"venue_key": key, "venue": name, "city": city, "country": cc, "source": "Meteostat", "station_id": sid,
                 "seasons_with_wind": share("wspd"), "seasons_with_precip": share("prcp"), "seasons_with_gust": share("wpgt")}
        rows += _clim_rows(d, label, (9, 10, 11, 12), 0.1)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, "venue_climatology_international.csv"), index=False, lineterminator="\n")
    return out


def write_ms_coverage():
    """Share of non-null values per Meteostat station-year, Sep-Dec (every station-year file used or fetched for this dataset)."""
    used = {}
    for key, v in VENUES.items():
        used.setdefault(v[8], []).append("venue:" + key)
    for key, s in MS_FALLBACK.items():
        used.setdefault(s, []).append("fallback:" + key)
    for icao, s in XCHECK.items():
        used.setdefault(s, []).append("cross-check:" + icao)
    meta = ms_station_meta()
    rows = []
    for sid, use in used.items():
        for y in range(2014, 2026):
            d = load_ms(sid, y)
            if d is None:
                continue
            d = d[d.t.dt.month.isin([9, 10, 11, 12])]
            rows.append({"station_id": sid, "station_name": meta[sid]["name"]["en"], "used_for": ";".join(use), "year": y,
                         "rows_sep_dec": len(d), "wind_share": round(float(d.wspd.notna().mean()), 3),
                         "precip_share": round(float(d.prcp.notna().mean()), 3),
                         "precip_positive_share": round(float((d.prcp > 0).mean()), 3),
                         "gust_share": round(float(d.wpgt.notna().mean()), 3), "condition_code_share": round(float(d.coco.notna().mean()), 3)})
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "meteostat_station_year_coverage.csv"), index=False, lineterminator="\n")


def write_climatology_us(stations):
    """The 30 US stadiums from the cached IEM routine reports (primary station), Sep-Jan, seasons 2014-2025."""
    rows = []
    for st in stations.itertuples():
        tz = US_TZ[st.stadium_id]
        yrs = [y for y in CLIM_YEARS if load_obs(st.station_id, y, "routine") is not None]
        parts = [load_obs(st.station_id, y, "routine") for y in yrs]
        if not parts:
            continue
        d = pd.concat(parts, ignore_index=True)
        d["local"] = (d.valid + pd.Timedelta(minutes=7)).dt.floor("h").dt.tz_localize("UTC").dt.tz_convert(tz)   # :53 report -> next hour stamp
        d = d.sort_values(["local", "p01"]).drop_duplicates("local", keep="last")
        d = d.assign(wind_mph=d.sknt * KT_TO_MPH, gust_mph=d.gust * KT_TO_MPH, temp_f=d.tmpf, dir=d.drct,
                     prcp_mm=(d.p01 * 25.4).round(3))
        # season = the NFL season starting in Aug-Dec; Jan belongs to the season that began the year before (2014-2025 seasons only)
        sy = np.where(d.local.dt.month >= 8, d.local.dt.year, d.local.dt.year - 1)
        d = d[(sy >= CLIM_YEARS.start) & (sy <= CLIM_YEARS.stop - 1)]
        label = {"stadium_id": st.stadium_id, "stadium": st.stadium, "source": "IEM ASOS", "station_id": st.station_id,
                 "seasons": ";".join(str(y) for y in yrs)}
        rows += _clim_rows(d, label, (9, 10, 11, 12, 1), 0.254)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(OUT, "venue_climatology_us.csv"), index=False, lineterminator="\n")
    return out


def apply_overrides(g):
    """nflverse lists some neutral-site games (location == 'Neutral') under the home team's US stadium_id although they were
    played elsewhere.  data/venue_overrides.csv (game_id, actual_venue, city, country, source_url, note[, actual_stadium_id])
    gives the real venue.  Non-US venue -> weather blank, status international_no_asos.  US venue -> that venue's station if
    actual_stadium_id is in STADIUMS, else blank with status neutral_site_unmapped.  nflverse columns are never altered."""
    g["venue_actual"] = g.stadium
    g["wx_stadium"] = g.stadium_id
    g["ov"] = ""
    g["roof_actual"] = g.roof
    p = os.path.join(OUT, "venue_overrides.csv")
    if not os.path.exists(p):
        return g
    ov = pd.read_csv(p, dtype=str, keep_default_na=False)
    for o in ov.to_dict("records"):
        m = g.game_id == o["game_id"]
        if not m.any():
            continue
        if o.get("kind", "venue") == "roof":      # nflverse stadium_id is already the real venue; only the roof state differs
            g.loc[m, "roof_actual"] = o["roof_actual"]
            continue
        g.loc[m, "venue_actual"] = o["actual_venue"]
        g.loc[m, "roof_actual"] = o.get("roof_actual", "")      # nflverse roof describes the listed (wrong) venue; blank if no source
        if o["country"].strip().upper() not in ("US", "USA", "UNITED STATES"):
            g.loc[m, "ov"] = "intl"
        elif o.get("actual_stadium_id", "") in STADIUMS:
            g.loc[m, "wx_stadium"] = o["actual_stadium_id"]
            g.loc[m, "ov"] = "us_mapped"
        else:
            g.loc[m, "ov"] = "unmapped"
    return g


# --------------------------------------------------------------------------------------------------- main
COLS = ["game_id", "season", "game_type", "week", "gameday", "kickoff_utc", "away_team", "home_team", "stadium_id", "stadium",
        "venue_actual", "roof", "roof_actual", "surface", "station_id", "station_name", "station_km", "used_fallback", "n_obs_routine", "n_obs_total",
        "temp_f_mean", "wind_mph_mean", "wind_dir_deg", "gust_mph_max", "gust_reported", "precip_in", "precip_trace",
        "hours_with_precip", "rain", "snow", "thunder", "category", "nflverse_wind", "nflverse_temp", "weather_status",
        "season_complete"]
if INTL_ON:
    COLS.insert(COLS.index("season_complete"), "weather_source")


def main():
    no_fetch = "--no-fetch" in sys.argv
    os.makedirs(os.path.join(RAW, "asos"), exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    g = load_games()
    assert g.roof.notna().all(), "games with unknown roof: %s" % g[g.roof.isna()].game_id.tolist()
    g = apply_overrides(g)
    # weather_pre = what the weather step does with each game: venue overrides first, then roof, then the venue list
    g["weather_pre"] = "compute"
    g.loc[g.stadium_id.isin(INTL), "weather_pre"] = "international_no_asos"
    g.loc[g.ov == "us_mapped", "weather_pre"] = "compute"
    g.loc[g.ov == "intl", "weather_pre"] = "international_no_asos"
    g.loc[g.ov == "unmapped", "weather_pre"] = "neutral_site_unmapped"
    # roof_actual (nflverse roof, or the sourced roof state from venue_overrides.csv) decides indoor
    g.loc[g.roof_actual.isin(INDOOR_ROOFS) & (g.ov != "unmapped"), "weather_pre"] = "indoor"
    calc = g[g.weather_pre == "compute"]
    missing_map = sorted(set(calc.wx_stadium) - set(STADIUMS))
    if missing_map:
        raise SystemExit("stadium_id without station mapping: %s" % missing_map)
    t0 = time.time()
    # station metadata (name, lat, lon)
    icaos = {STADIUMS[s][2] for s in set(calc.wx_stadium)} | {STADIUMS[s][3] for s in set(calc.wx_stadium)}
    if not no_fetch:
        fetch_meta(icaos)
    meta = json.load(open(os.path.join(RAW, "station_meta.json")))
    # pass 1: primary stations for every station-season that has computed games
    need = sorted({(STADIUMS[r.wx_stadium][2], r.season) for r in calc.itertuples()})
    print("primary station-seasons:", len(need), flush=True)
    if not no_fetch:
        for i, (icao, season) in enumerate(need):
            fetch_station_season(icao, season)
            if i % 20 == 0:
                print("  fetched %d/%d  %s %d  (%.0fs)" % (i, len(need), icao, season, time.time() - t0), flush=True)
    # compute with the primary; find games that need the fallback
    rows, need_fb = {}, []
    for r in calc.itertuples():
        prim, fb = STADIUMS[r.wx_stadium][2], STADIUMS[r.wx_stadium][3]
        res = compute_game(r.kickoff, prim, r.season)
        if res is None or res["n_obs_routine"] < 3:
            need_fb.append((fb, r.season))
        rows[r.game_id] = res
    need_fb = sorted(set(need_fb))
    print("fallback station-seasons needed:", len(need_fb), flush=True)
    if not no_fetch:
        for icao, season in need_fb:
            fetch_station_season(icao, season)
        fetch_meta({x[0] for x in need_fb})
        meta = json.load(open(os.path.join(RAW, "station_meta.json")))
    # international games: Meteostat hourly files (one file per station-year, only years with a game before the files end)
    ms_meta = ms_station_meta() if INTL_ON else None
    intl = [r for r in g[g.weather_pre == "international_no_asos"].itertuples() if venue_key(r)] if INTL_ON else []
    if INTL_ON and not no_fetch:
        ms_need = sorted({(s, y) for r in intl if r.kickoff <= MS_LAST_DATA
                          for s in (VENUES[venue_key(r)][8], MS_FALLBACK.get(venue_key(r)))
                          for y in {r.kickoff.year, (r.kickoff + pd.Timedelta(hours=WIN_H)).year} if s})
        print("meteostat station-years for games:", len(ms_need), flush=True)
        for sid, y in ms_need:
            fetch_ms(sid, y)
        fetch_ms_extra()
    ms_rows, ms_nodata = {}, {}
    for r in intl:
        key = venue_key(r)
        res, sid, used = compute_game_ms(r.kickoff, VENUES[key][8]), VENUES[key][8], False
        if (res is None or res["n_obs_routine"] < 3) and key in MS_FALLBACK:
            res2 = compute_game_ms(r.kickoff, MS_FALLBACK[key])
            if res2 is not None and res2["n_obs_routine"] >= 3:
                res, sid, used = res2, MS_FALLBACK[key], True
        if res is not None and res["n_obs_routine"] >= 3:
            ms_rows[r.game_id] = (key, res, sid, used)
        else:
            ms_nodata[r.game_id] = (key, res, VENUES[key][8], False)
    print("meteostat games filled: %d, no data: %d" % (len(ms_rows), len(ms_nodata)), flush=True)
    # final per-game rows
    out = []
    for r in g.itertuples():
        base = {"game_id": r.game_id, "season": r.season, "game_type": r.game_type, "week": r.week, "gameday": r.gameday,
                "kickoff_utc": r.kickoff.strftime("%Y-%m-%dT%H:%MZ"), "away_team": r.away_team, "home_team": r.home_team,
                "stadium_id": r.stadium_id, "stadium": r.stadium, "venue_actual": r.venue_actual, "roof": r.roof, "roof_actual": r.roof_actual,
                "surface": r.surface, "nflverse_wind": r.wind, "nflverse_temp": r.temp, "season_complete": r.season_complete}
        if r.weather_pre == "indoor":
            base.update(category="indoor", weather_status="indoor")
        elif r.game_id in ms_rows or r.game_id in ms_nodata:
            key, res, sid, used = (ms_rows.get(r.game_id) or ms_nodata[r.game_id])
            st = ms_meta[sid]
            base.update(station_id=sid, station_name=st["name"]["en"], used_fallback=used,
                        station_km=round(haversine_km(VENUES[key][3], VENUES[key][4], st["location"]["latitude"],
                                                      st["location"]["longitude"]), 1))
            if r.game_id in ms_rows:
                base.update({k: v for k, v in res.items() if k in COLS})
                base.update(category=classify(res), weather_status="ok_meteostat", weather_source="Meteostat")
                if not res["codes_ok"]:
                    base.update(rain=pd.NA, snow=pd.NA, thunder=pd.NA)      # no condition codes for these hours
                if np.isnan(res["precip_in"]):      # Meteostat has no precipitation amount for this station-year: keep wind and temperature
                    base.update(weather_status="ok_meteostat_no_precip", category=np.nan, precip_in=np.nan, hours_with_precip=pd.NA)
                if r.roof_actual == "retractable_unknown":
                    base.update(weather_status="roof_state_unknown")
            else:      # the Meteostat bulk files end in March 2026: no data for later games
                base.update(n_obs_routine=(res or {}).get("n_obs_routine", 0), n_obs_total=(res or {}).get("n_obs_total", 0),
                            weather_status="international_no_data")
        elif r.weather_pre != "compute":
            base.update(weather_status=r.weather_pre)      # international_no_asos (no venue match) or neutral_site_unmapped
        else:
            prim, fb = STADIUMS[r.wx_stadium][2], STADIUMS[r.wx_stadium][3]
            lat, lon = STADIUMS[r.wx_stadium][0], STADIUMS[r.wx_stadium][1]
            res, used, sid = rows[r.game_id], False, prim
            if res is None or res["n_obs_routine"] < 3:
                res2 = compute_game(r.kickoff, fb, r.season)
                if res2 is not None and res2["n_obs_routine"] >= 3:
                    res, used, sid = res2, True, fb
            base.update(station_id=sid, used_fallback=used)
            if sid in meta:
                base.update(station_name=meta[sid]["name"],
                            station_km=round(haversine_km(lat, lon, meta[sid]["lat"], meta[sid]["lon"]), 1))
            if res is None or res["n_obs_routine"] < 3:
                base.update(n_obs_routine=(res or {}).get("n_obs_routine", 0), n_obs_total=(res or {}).get("n_obs_total", 0),
                            weather_status="insufficient_obs", used_fallback=False, station_id=prim)
                if prim in meta:
                    base.update(station_name=meta[prim]["name"],
                                station_km=round(haversine_km(lat, lon, meta[prim]["lat"], meta[prim]["lon"]), 1))
            else:
                base.update({k: v for k, v in res.items() if k in COLS})
                base.update(category=classify(res), weather_status="ok")
            base["weather_source"] = "IEM ASOS"
        out.append(base)
    df = pd.DataFrame(out)
    for c in COLS:
        if c not in df:
            df[c] = np.nan
    # field axis and wind components: axis from data/stadium_orientation.csv (OpenStreetMap-derived, see scripts/orientation.py)
    axis = {}
    op = os.path.join(OUT, "stadium_orientation.csv")
    if os.path.exists(op):
        od = pd.read_csv(op, dtype={"venue_id": str})
        axis = {r.venue_id: float(r.field_axis_deg) for r in od.itertuples() if not pd.isna(r.field_axis_deg)}
    wxm = g.set_index("game_id").wx_stadium
    vk = {r.game_id: venue_key(r) for r in g[g.weather_pre == "international_no_asos"].itertuples()} if INTL_ON else {}
    ax, keys = [], []
    for r in df.itertuples():
        key = wxm.get(r.game_id) if r.weather_status == "ok" else (vk.get(r.game_id) if r.weather_status in
              ("ok_meteostat", "ok_meteostat_no_precip", "roof_state_unknown", "international_no_data") else None)
        ax.append(axis.get(key, np.nan))
        keys.append(key)
    df["field_axis_deg"] = ax
    df["venue_id"] = keys
    th = np.radians(df.wind_dir_deg.astype(float) - df.field_axis_deg)
    df["crosswind_mph"] = (df.wind_mph_mean.astype(float) * np.sin(th)).abs()
    df["along_field_mph"] = (df.wind_mph_mean.astype(float) * np.cos(th)).abs()
    df.loc[df.weather_status == "international_no_data", ["crosswind_mph", "along_field_mph"]] = np.nan
    df["wind_dir_deg"] = df.wind_dir_deg.round(0).astype("Int64").clip(upper=359)
    for c, nd in (("station_km", 1), ("temp_f_mean", 1), ("wind_mph_mean", 1), ("gust_mph_max", 1), ("precip_in", 3), ("field_axis_deg", 1),
               ("crosswind_mph", 1), ("along_field_mph", 1)):
        df[c] = df[c].astype(float).round(nd)
    for c in ("n_obs_routine", "n_obs_total", "hours_with_precip"):
        df[c] = df[c].astype("Int64")
    for c in ("used_fallback", "gust_reported", "precip_trace", "rain", "snow", "thunder"):
        df[c] = df[c].astype("boolean")
    # the OpenStreetMap-derived columns (ODbL 1.0) go to their own file, keeping nfl_game_weather.csv free of them
    wc = df.loc[df.field_axis_deg.notna(), ["game_id", "venue_id", "field_axis_deg", "crosswind_mph", "along_field_mph"]]
    wc.to_csv(os.path.join(OUT, "nfl_game_wind_components.csv"), index=False, lineterminator="\n")
    df = df[COLS]
    df.to_csv(os.path.join(OUT, "nfl_game_weather.csv"), index=False, lineterminator="\n")
    # neutral_site_verification.csv keeps the result of checking each neutral-site game against a source; only the weather status is refreshed here
    nvp = os.path.join(OUT, "neutral_site_verification.csv")
    if os.path.exists(nvp):
        nv = pd.read_csv(nvp, dtype=str, keep_default_na=False)
        nv["weather_status_now"] = nv.game_id.map(df.set_index("game_id").weather_status).fillna("")
        nv.to_csv(nvp, index=False, lineterminator="\n")
    # stations.csv
    srows = []
    latest_name = g.sort_values("kickoff").groupby("stadium_id").stadium.last()
    wx = g.set_index("game_id").wx_stadium
    df["_wx"] = df.game_id.map(wx)
    for sid in sorted(set(calc.wx_stadium)):
        lat, lon, prim, fb = STADIUMS[sid]
        seasons = sorted(set(df[(df._wx == sid) & (df.weather_status == "ok")].season))
        pm = meta.get(prim, {})
        srows.append({"stadium_id": sid, "stadium": latest_name[sid], "lat": lat, "lon": lon, "station_id": prim,
                      "station_name": pm.get("name"), "station_lat": pm.get("lat"), "station_lon": pm.get("lon"),
                      "station_km": round(haversine_km(lat, lon, pm["lat"], pm["lon"]), 1) if pm else np.nan,
                      "fallback_station_id": fb, "seasons_used": ";".join(str(s) for s in seasons)})
    pd.DataFrame(srows).to_csv(os.path.join(OUT, "stations.csv"), index=False, lineterminator="\n")
    if INTL_ON:
        write_venues(g, ms_meta, df)
        write_climatology_international()
        write_ms_coverage()
        write_climatology_us(pd.DataFrame(srows))
    print(df.weather_status.value_counts().to_dict())
    print(df.category.value_counts(dropna=False).to_dict())
    print("done in %.0fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
