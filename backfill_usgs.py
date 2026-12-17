"""One-time load of older USGS earthquakes, so NOAA's list can be matched back to 1921.

Gets every magnitude 4+ earthquake and loads them into raw_usgs_history in one go.
Running it again replaces the table. The nightly copies carry on from there.
"""
import datetime as dt, gzip, json, os, sys, tempfile, time

from google.cloud import bigquery

from capture import FIRST_YEAR, USGS, get
from load import SCHEMA

LIMIT = 20000  # the most USGS returns in one request
MIN_MAGNITUDE = 4


def fetch(start, end):
    """Every earthquake from start up to end, splitting the dates when there are too many."""
    when = {"minmagnitude": MIN_MAGNITUDE, "starttime": start.isoformat(), "endtime": end.isoformat()}
    count = get(f"{USGS.rsplit('/', 1)[0]}/count", {"format": "geojson", **when})["count"]
    if count >= LIMIT:
        middle = start + (end - start) / 2
        yield from fetch(start, middle)
        yield from fetch(middle, end)
        return
    features = get(USGS, {"format": "geojson", **when})["features"] if count else []
    if len(features) < count:
        raise RuntimeError(f"{start} to {end}: USGS says {count}, got {len(features)}")
    yield from features


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    seen = set()
    with tempfile.TemporaryFile() as raw:
        with gzip.open(raw, "wt", encoding="utf-8") as out:
            for year in range(FIRST_YEAR, today.year + 1):
                before = len(seen)
                for f in fetch(dt.datetime(year, 1, 1), dt.datetime(year + 1, 1, 1)):
                    if f["id"] not in seen:  # the edges of two date ranges can overlap
                        seen.add(f["id"])
                        out.write(json.dumps({"saved_on": str(today), "id": f["id"], "record": f}) + "\n")
                print(year, len(seen) - before, flush=True)
                time.sleep(0.5)
        raw.seek(0)
        project = os.environ["GCP_PROJECT"]
        client = bigquery.Client(project=project, location="US")
        job = client.load_table_from_file(raw, f"{project}.earthquakes.raw_usgs_history", job_config=bigquery.LoadJobConfig(
            schema=SCHEMA, source_format="NEWLINE_DELIMITED_JSON", write_disposition="WRITE_TRUNCATE"))
        job.result()
    if job.output_rows != len(seen):
        raise RuntimeError(f"sent {len(seen)} rows, BigQuery has {job.output_rows}")
    print(f"{len(seen)} earthquakes loaded")


if __name__ == "__main__":
    sys.exit(main())
