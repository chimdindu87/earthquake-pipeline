"""Save today's copy of the two earthquake sources, exactly as received.

NOAA: every significant earthquake since 1921, with deaths and damage.
USGS: every magnitude 4+ earthquake in the last 30 days.

A copy is written only when something changed, so each file marks a real change.
Uses the Python standard library only.
"""
import csv, datetime as dt, gzip, json, pathlib, sys, time, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).parent / "data"
NOAA = "https://gis.ngdc.noaa.gov/arcgis/rest/services/web_mercator/hazards/MapServer/5/query"
USGS = "https://earthquake.usgs.gov/fdsnws/event/1/query"
FIRST_YEAR = 1921


def get(url, params, tries=4):
    """Fetch JSON, waiting longer after each failure."""
    req = urllib.request.Request(f"{url}?{urllib.parse.urlencode(params)}",
                                 headers={"User-Agent": "earthquake-pipeline (github.com/chimdindu87/earthquake-pipeline)"})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                body = json.load(r)
            if "error" in body:  # the NOAA service reports errors with a 200 status
                raise RuntimeError(body["error"])
            return body
        except Exception as e:
            if n == tries - 1:
                raise
            print(f"  try {n + 1} failed ({e}), waiting")
            time.sleep(10 * 3 ** n)


def noaa_years(start, end):
    """The service returns 1,000 rows at most, so split the years until each part fits."""
    body = get(NOAA, {"f": "json", "where": f"YEAR>={start} AND YEAR<={end}", "outFields": "*",
                      "returnGeometry": "false", "orderByFields": "ID"})
    if body.get("exceededTransferLimit"):
        if start == end:
            raise RuntimeError(f"too many rows in {start}")
        mid = (start + end) // 2
        return noaa_years(start, mid) + noaa_years(mid + 1, end)
    return [f["attributes"] for f in body["features"]]


def noaa(today):
    rows = sorted(noaa_years(FIRST_YEAR, today.year), key=lambda r: r["ID"])
    expected = get(NOAA, {"f": "json", "where": f"YEAR>={FIRST_YEAR} AND YEAR<={today.year}",
                          "returnCountOnly": "true"})["count"]
    if len(rows) != expected or len({r["ID"] for r in rows}) != expected:
        raise RuntimeError(f"NOAA says {expected} rows, got {len(rows)}")
    return rows


def usgs(today):
    body = get(USGS, {"format": "geojson", "minmagnitude": 4,
                      "starttime": today - dt.timedelta(days=30), "endtime": today + dt.timedelta(days=1)})
    return sorted(body["features"], key=lambda f: f["id"])


def last_rows(folder):
    files = sorted(folder.glob("*.json.gz"))
    return json.loads(gzip.decompress(files[-1].read_bytes())) if files else None


def save(name, rows, today):
    """Write the copy if it differs from the last one. Returns True if written."""
    folder = ROOT / "raw" / name
    folder.mkdir(parents=True, exist_ok=True)
    old = last_rows(folder)
    if not rows:
        raise RuntimeError(f"{name} returned nothing")
    if name == "noaa" and old and len(rows) < 0.98 * len(old):
        raise RuntimeError(f"NOAA dropped from {len(old)} to {len(rows)} rows. Not saving, please check")
    if old == rows:
        return False
    text = json.dumps(rows, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    (folder / f"{today}.json.gz").write_bytes(gzip.compress(text, mtime=0))
    return True


def log(name, status, rows, changed, note=""):
    path = ROOT / "runs.csv"
    path.parent.mkdir(exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["run_at_utc", "source", "status", "rows", "changed", "note"])
        w.writerow([dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), name, status, rows, changed, note])


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    failed = False
    for name, pull in (("noaa", noaa), ("usgs", usgs)):  # one source failing must not stop the other
        try:
            rows = pull(today)
            changed = save(name, rows, today)
            log(name, "ok", len(rows), changed)
            print(f"{name}: {len(rows)} rows, {'saved' if changed else 'no change'}")
        except Exception as e:
            failed = True
            log(name, "failed", 0, False, str(e)[:200])
            print(f"{name}: FAILED {e}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
