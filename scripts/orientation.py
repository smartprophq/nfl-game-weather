r"""Field orientation (end-zone axis, degrees from true north, 0-179) for each stadium, computed from OpenStreetMap pitch outlines.

Run:  py -3.12 -I scripts/orientation.py            (queries Overpass for venues not cached, then writes data/stadium_orientation.csv)
      py -3.12 -I scripts/orientation.py --no-fetch (cache only)

One Overpass request per venue (>= 5 s apart, UA "research-client"), cached under raw/osm/.  For each venue: closed ways tagged
leisure=pitch within 400 m of the stadium point, area 3,500-12,000 m2, centre within 100 m of the stadium point (a nearer rule than the
query radius, so practice fields beside a stadium are not mistaken for it); a pitch tagged american_football is preferred, then the
one closest to the stadium point.  Axis = long side of the minimum-area rotated rectangle around the pitch outline.
Output contains OpenStreetMap-derived values: (c) OpenStreetMap contributors, ODbL 1.0 (see ORIENTATION-LICENSE.md).
"""
import csv
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build  # noqa: E402  (STADIUMS, VENUES)

OVERPASS = "https://overpass-api.de/api/interpreter"
UA = "research-client"
PAUSE_S = 5.5
RADIUS_M = 400
MAX_CENTROID_M = 100      # a pitch whose centre is farther than this from the stadium point is not taken as the stadium field
CACHE = os.path.join(ROOT, "raw", "osm")


def venues():
    """[(venue_id, venue name, lat, lon, kind)] : 30 US stadium ids (stations.csv names) + 13 non-US venues."""
    names = {}
    p = os.path.join(ROOT, "data", "stations.csv")
    with open(p, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            names[r["stadium_id"]] = r["stadium"]
    out = [(sid, names.get(sid, sid), v[0], v[1], "US") for sid, v in sorted(build.STADIUMS.items())]
    out += [(k, v[0], v[3], v[4], "international") for k, v in build.VENUES.items()]
    return out


def query(lat, lon):
    return ('[out:json][timeout:60];(way(around:%d,%.6f,%.6f)["leisure"="pitch"];);out tags geom meta;' % (RADIUS_M, lat, lon))


def fetch(vid, lat, lon):
    p = os.path.join(CACHE, "%s.json" % vid)
    if os.path.exists(p) and os.path.getsize(p) > 0:
        return json.load(open(p, encoding="utf-8"))
    os.makedirs(CACHE, exist_ok=True)
    data = urllib.parse.urlencode({"data": query(lat, lon)}).encode()
    last = None
    for attempt in (1, 2, 3):
        time.sleep(PAUSE_S if attempt == 1 else 45)
        try:
            req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            js = json.loads(body)
            json.dump(js, open(p, "w", encoding="utf-8"))
            return js
        except Exception as e:  # noqa: BLE001
            last = "%s: %s" % (type(e).__name__, e)
    raise RuntimeError("Overpass failed for %s after 2 retries: %s" % (vid, last))


def to_xy(geom, lat0, lon0):
    k = 111320.0
    return np.array([[(g["lon"] - lon0) * k * math.cos(math.radians(lat0)), (g["lat"] - lat0) * k] for g in geom])


def hull(pts):
    p = sorted(map(tuple, pts))
    if len(p) <= 2:
        return np.array(p)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for q in p:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], q) <= 0:
            lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(up) >= 2 and cross(up[-2], up[-1], q) <= 0:
            up.pop()
        up.append(q)
    return np.array(lo[:-1] + up[:-1])


def long_axis_bearing(xy):
    """Bearing (0-179.9, degrees clockwise from north) of the long side of the minimum-area rectangle around the points."""
    h = hull(xy)
    best = None
    for i in range(len(h)):
        d = h[(i + 1) % len(h)] - h[i]
        n = math.hypot(*d)
        if n < 1e-6:
            continue
        u = d / n
        v = np.array([-u[1], u[0]])
        a, b = h @ u, h @ v
        w, hh = a.max() - a.min(), b.max() - b.min()
        if best is None or w * hh < best[0]:
            long_vec = u if w >= hh else v
            best = (w * hh, long_vec, max(w, hh), min(w, hh))
    _, lv, L, W = best
    bearing = math.degrees(math.atan2(lv[0], lv[1])) % 180.0      # x = east, y = north
    return bearing, L, W


def polygon_area(xy):
    x, y = xy[:, 0], xy[:, 1]
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2


def pick(js, lat, lon):
    cands = []
    for el in js.get("elements", []):
        g = el.get("geometry") or []
        if len(g) < 4 or (g[0]["lat"], g[0]["lon"]) != (g[-1]["lat"], g[-1]["lon"]):
            continue
        xy = to_xy(g, lat, lon)
        area = polygon_area(xy)
        if not 3500 <= area <= 12000:
            continue
        cen = xy[:-1].mean(axis=0)
        dist = float(math.hypot(*cen))
        sport = el.get("tags", {}).get("sport", "")
        if set(sport.split(";")) & {"cricket", "baseball", "softball", "australian_football", "athletics"}:
            continue                    # ovals and diamonds: no rectangle long axis that an NFL field would follow
        cands.append(("american_football" in sport.split(";") or sport == "american_football", -dist, el, xy, area, dist, sport))
    if not cands:
        return None
    cands.sort(key=lambda c: (c[0], c[1]), reverse=True)
    near = [c for c in cands if c[5] <= MAX_CENTROID_M]
    if not near:
        far = max(cands, key=lambda c: c[1])        # nearest rejected candidate (largest -dist)
        return ("far", far), len(cands)
    return near[0], len(near)


def main():
    no_fetch = "--no-fetch" in sys.argv
    rows = []
    for vid, name, lat, lon, kind in venues():
        p = os.path.join(CACHE, "%s.json" % vid)
        if no_fetch and not os.path.exists(p):
            js = None
        else:
            try:
                js = fetch(vid, lat, lon)
            except RuntimeError as e:
                print("FAILED", vid, e, flush=True)
                js = None
        row = {"venue_id": vid, "venue": name, "venue_kind": kind, "osm_way_id": "", "field_axis_deg": "", "method": "",
               "osm_last_edit": "", "pitch_sport_tag": "", "pitch_area_m2": "", "pitch_length_m": "", "pitch_width_m": "",
               "pitch_centroid_m_from_stadium_point": "", "candidate_pitches": 0, "note": "",
               "attribution": "(c) OpenStreetMap contributors, ODbL 1.0"}
        if js is None:
            row["note"] = "not queried (no cached Overpass response; re-run scripts/orientation.py)"
        else:
            got = pick(js, lat, lon)
            if got is None:
                row["note"] = ("no closed leisure=pitch way of 3,500-12,000 m2 within %d m (cricket, baseball, softball, athletics and "
                               "Australian-football pitches are skipped)" % RADIUS_M)
            elif got[0][0] == "far":
                (_, _, el, xy, area, dist, sport) = got[0][1]
                b_far, _, _ = long_axis_bearing(xy[:-1])
                row["candidate_pitches"] = got[1]
                row["note"] = ("no pitch within %d m of the stadium point; nearest pitch of the right size is way %s (%s) at %d m, "
                               "not used (axis would be %.1f)" % (MAX_CENTROID_M, el["id"], sport or "no sport tag", round(dist), b_far))
            else:
                (is_af, _, el, xy, area, dist, sport), n = got
                bearing, L, W = long_axis_bearing(xy[:-1])
                row.update(osm_way_id=el["id"], field_axis_deg=round(bearing, 1),
                           method="osm_pitch_american_football" if is_af else "osm_pitch_other_sport",
                           osm_last_edit=el.get("timestamp", ""), pitch_sport_tag=sport, pitch_area_m2=round(area),
                           pitch_length_m=round(L, 1), pitch_width_m=round(W, 1),
                           pitch_centroid_m_from_stadium_point=round(dist), candidate_pitches=n)
        rows.append(row)
    cols = list(rows[0].keys())
    with open(os.path.join(ROOT, "data", "stadium_orientation.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    ok = [r for r in rows if r["field_axis_deg"] != ""]
    print("venues %d, with axis %d, without %d" % (len(rows), len(ok), len(rows) - len(ok)))


if __name__ == "__main__":
    main()
