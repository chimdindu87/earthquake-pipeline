"""Write the app's data from the final BigQuery table, after every check has passed.

docs/earthquakes.js  every earthquake, in the compact form the app reads
docs/info.js         the totals and dates the app shows in its text

A file is written only when something in it changed. No new file is written if the data shrank
suddenly, so the app keeps showing the last good one.
"""
import csv, json, os, pathlib, re, sys

from google.cloud import bigquery

ROOT = pathlib.Path(__file__).parent
DOCS = ROOT / "docs"
# The app reads each earthquake as a plain list, in this order. Adding a field? Put it at the end
FIELDS = ["year", "month", "day", "hour", "minute", "magnitude", "depth_km", "latitude", "longitude", "country",
          "region_code", "shaking_intensity", "deaths", "deaths_size_code", "injuries", "damage_usd_millions",
          "damage_size_code", "homes_destroyed", "caused_tsunami", "place"]
SQL = """
    SELECT *, EXTRACT(HOUR FROM happened_at) AS hour, EXTRACT(MINUTE FROM happened_at) AS minute
    FROM `{project}.earthquakes.app_earthquakes`
    ORDER BY year, IFNULL(month, 0), IFNULL(day, 0), IFNULL(happened_at, TIMESTAMP '1900-01-01'), noaa_id
"""


def short(value):
    """Whole numbers lose the .0 and blanks become 0, which the app reads as "not recorded"."""
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, float):
        value = round(value, 2)
        return int(value) if value.is_integer() else value
    return value


def pack(rows):
    countries = sorted({r["country"] for r in rows})
    number = {c: i for i, c in enumerate(countries)}
    quakes = []
    for r in rows:
        values = {**r, "country": number[r["country"]]}
        if values["damage_usd_millions"] is not None:
            values["damage_usd_millions"] = round(values["damage_usd_millions"], 1)
        quakes.append([short(values[f]) for f in FIELDS])
    return {"c": countries, "e": quakes}


def last_check():
    """The last day NOAA answered, even if nothing had changed."""
    with open(ROOT / "data" / "runs.csv") as f:
        return [r["run_at_utc"][:10] for r in csv.DictReader(f) if r["source"] == "noaa" and r["status"] == "ok"][-1]


def info(rows):
    newest = max((r["year"], r["month"] or 0, r["day"] or 0) for r in rows)
    return {"earthquakes": len(rows), "deaths": sum(r["deaths"] or 0 for r in rows),
            "first_year": min(r["year"] for r in rows), "newest": "%d-%02d-%02d" % newest,
            "noaa_changed": str(rows[0]["noaa_copy_from"]), "noaa_checked": last_check()}


def read(path):
    return json.loads(re.search(r"=(.*);", path.read_text()).group(1)) if path.exists() else None


def write(name, variable, data):
    path = DOCS / name
    if read(path) == data:
        return print(f"{name}: no change")
    path.write_text(f"window.{variable}={json.dumps(data, ensure_ascii=False, separators=(',', ':'))};\n")
    print(f"{name}: written")


def check(quakes, facts, old):
    """Last look before the app sees it. The file must add up, and must not have shrunk."""
    if sum(q[FIELDS.index("deaths")] for q in quakes["e"]) != facts["deaths"]:
        raise RuntimeError("The deaths in the file don't match the table")
    if old and len(quakes["e"]) < 0.98 * len(old["e"]):
        raise RuntimeError(f"Dropped from {len(old['e'])} to {len(quakes['e'])} earthquakes. Not writing, please check")


def main():
    project = os.environ["GCP_PROJECT"]
    client = bigquery.Client(project=project, location="US")
    rows = [dict(r) for r in client.query_and_wait(SQL.format(project=project))]
    if not rows:
        raise RuntimeError("The final table is empty")
    quakes, facts = pack(rows), info(rows)
    DOCS.mkdir(exist_ok=True)
    check(quakes, facts, read(DOCS / "earthquakes.js"))
    write("earthquakes.js", "EQ", quakes)
    write("info.js", "EQ_INFO", facts)
    print(facts)


if __name__ == "__main__":
    sys.exit(main())
