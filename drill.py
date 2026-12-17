"""Fire drill: plant bad data on purpose and see if the checks catch it.

It works on a copy of the NOAA data, in tables that start with "drill_". The real tables are
never written to, and the copy is deleted at the end.

The copy holds two days. The first is the newest real copy. The second is the same data with one
problem planted in it, as if NOAA had sent it to us tonight.

    python drill.py         try every problem, one at a time. Fails if the checks miss any
    python drill.py alarm   plant one and leave it there, so the next dbt run fails
    python drill.py clean   delete the copy
"""
import json, os, subprocess, sys

from google.cloud import bigquery

PROJECT = os.environ["GCP_PROJECT"]
DATA = f"{PROJECT}.earthquakes"
HELD_BACK = ["noaa_toll_changes", "app_earthquakes"]  # these must keep their last good version
TABLES = ["raw_noaa", "stg_noaa", *HELD_BACK]
DBT = ["dbt", "build", "--profiles-dir", ".", "--vars", json.dumps({"prefix": "drill_"}),
       "--select", "source:raw.raw_noaa", "stg_noaa", *HELD_BACK,
       "--exclude", "resource_type:unit_test", "--indirect-selection", "cautious"]
HAITI = "LAX_INT64(record.YEAR) = 2010 AND LAX_INT64(record.DEATHS_TOTAL) = 316000"


def edit(change, where=HAITI):
    return f"UPDATE drill SET record = {change} WHERE saved_on = tonight AND {where}"


PROBLEMS = {
    "The same earthquake twice": f"INSERT drill SELECT * FROM drill WHERE saved_on = tonight AND {HAITI}",
    "A magnitude of 70 instead of 7.0": edit("JSON_SET(record, '$.EQ_MAGNITUDE', 70)"),
    "Latitude and longitude swapped": edit("JSON_SET(record, '$.LATITUDE', record.LONGITUDE, '$.LONGITUDE', record.LATITUDE)",
                                           "LAX_INT64(record.YEAR) = 2011 AND LAX_FLOAT64(record.EQ_MAGNITUDE) = 9.1"),
    "A death toll below zero": edit("JSON_SET(record, '$.DEATHS_TOTAL', -5)"),
    "An earthquake with no country": edit("JSON_SET(record, '$.COUNTRY', NULL)"),
    "An earthquake from the year 2062": edit("JSON_SET(record, '$.YEAR', 2062)"),
    "An extra zero on a death toll": edit("JSON_SET(record, '$.DEATHS_TOTAL', 3160000)"),
    "A death toll sent as words": edit("JSON_SET(record, '$.DEATHS_TOTAL', 'unknown', '$.DEATHS', 'unknown')"),
    "NOAA renames its deaths column": edit("JSON_REMOVE(JSON_SET(record, '$.TOTAL_DEATHS', record.DEATHS_TOTAL), '$.DEATHS_TOTAL')", "TRUE"),
}


def reset(client):
    """Put the copy back to two identical, healthy days."""
    client.query_and_wait(f"""
        CREATE OR REPLACE TABLE `{DATA}.drill_raw_noaa`
        OPTIONS (expiration_timestamp = TIMESTAMP_ADD(CURRENT_TIMESTAMP(), INTERVAL 1 DAY)) AS
        SELECT DATE_ADD(saved_on, INTERVAL day DAY) AS saved_on, id, record
        FROM `{DATA}.raw_noaa` CROSS JOIN UNNEST([0, 1]) AS day
        WHERE saved_on = (SELECT MAX(saved_on) FROM `{DATA}.raw_noaa`)""")


def plant(client, problem):
    reset(client)
    tonight = f"(SELECT MAX(saved_on) FROM `{DATA}.drill_raw_noaa`)"
    job = client.query(PROBLEMS[problem].replace("tonight", tonight).replace("drill ", f"`{DATA}.drill_raw_noaa` "))
    job.result()
    if not job.num_dml_affected_rows:
        raise RuntimeError(f"Nothing was planted for: {problem}")


def changed_at(client, prefix=""):
    """When each table was last written, so we can prove what was and wasn't touched."""
    return {t: client.get_table(f"{DATA}.{prefix}{t}").modified for t in TABLES}


def safe_tables(client):
    times = changed_at(client, "drill_")
    return [times[t] for t in HELD_BACK]


def dbt():
    """Run the checks on the copy. Returns the ones that failed, and the tables that were held back."""
    out = subprocess.run(DBT, capture_output=True, text=True)
    with open("target/run_results.json") as f:
        results = json.load(f)["results"]
    if any(r["status"] == "error" for r in results):
        print(out.stdout)
        raise RuntimeError("dbt broke, which is not the same as a check failing")
    name = lambda r: r["unique_id"].split(".")[2]
    return ([name(r) for r in results if r["status"] == "fail"],
            [name(r) for r in results if r["status"] == "skipped" and r["unique_id"].startswith("model.")])


def clean(client):
    for t in TABLES:
        client.delete_table(f"{DATA}.drill_{t}", not_found_ok=True)


def drill(client):
    real = changed_at(client)
    missed = []
    reset(client)
    failed, _ = dbt()
    if failed:
        raise RuntimeError(f"Healthy data should pass, but these failed: {failed}")
    print("PASSED  Healthy data, nothing planted")
    good = safe_tables(client)
    for problem in PROBLEMS:
        plant(client, problem)
        failed, held = dbt()
        kept = safe_tables(client) == good
        if failed and kept:
            print(f"CAUGHT  {problem}: {', '.join(failed)}")
        else:
            missed.append(problem)
            print(f"MISSED  {problem}")
            reset(client)
            dbt()
            good = safe_tables(client)
    if changed_at(client) != real:
        raise RuntimeError("A real table changed during the drill")
    print(f"\nCaught {len(PROBLEMS) - len(missed)} of {len(PROBLEMS)}. The real tables were not touched.")
    return missed


def main():
    client = bigquery.Client(project=PROJECT, location="US")
    todo = sys.argv[1] if len(sys.argv) > 1 else "drill"
    if todo == "clean":
        return clean(client)
    if todo == "alarm":
        return plant(client, "An extra zero on a death toll")
    return bool(drill(client))


if __name__ == "__main__":
    sys.exit(main())
