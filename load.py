"""Load the saved daily copies into BigQuery.

Each earthquake becomes one row: the day we saved it, its id, and the full record
exactly as received. dbt cleans it up later.

Copies that are not in BigQuery yet are loaded, plus the latest one, in case it was
saved again the same day. Loading a day again replaces it, so nothing counts twice.
"""
import gzip, json, os, pathlib, sys

from google.cloud import bigquery
from google.cloud.exceptions import NotFound

RAW = pathlib.Path(__file__).parent / "data" / "raw"
SOURCES = {"noaa": lambda r: str(r["ID"]), "usgs": lambda r: r["id"]}
SCHEMA = [
    bigquery.SchemaField("saved_on", "DATE", "REQUIRED", description="The day we saved this copy"),
    bigquery.SchemaField("id", "STRING", "REQUIRED", description="The source's own id for the earthquake"),
    bigquery.SchemaField("record", "JSON", "REQUIRED", description="The full record, exactly as received"),
]


def rows(path, source):
    day = path.name[:10]
    get_id = SOURCES[source]
    return [{"saved_on": day, "id": get_id(r), "record": r} for r in json.loads(gzip.decompress(path.read_bytes()))]


def loaded_days(client, table):
    try:
        client.get_table(table)
    except NotFound:
        return set()
    return {str(r.saved_on) for r in client.query_and_wait(f"SELECT DISTINCT saved_on FROM `{table}`")}


def load_source(client, dataset, source):
    table = f"{dataset}.raw_{source}"
    done = loaded_days(client, table)
    files = sorted((RAW / source).glob("*.json.gz"))
    for path in [p for p in files if p.name[:10] not in done or p == files[-1]]:
        data = rows(path, source)
        day = path.name[:10]
        job = client.load_table_from_json(
            data,
            f"{table}${day.replace('-', '')}",
            job_config=bigquery.LoadJobConfig(
                schema=SCHEMA,
                time_partitioning=bigquery.TimePartitioning(field="saved_on"),
                write_disposition="WRITE_TRUNCATE",
            ),
        )
        job.result()
        if job.output_rows != len(data):
            raise RuntimeError(f"{source} {day}: sent {len(data)} rows, BigQuery has {job.output_rows}")
        print(f"{source} {day}: {len(data)} rows loaded")


def main():
    project = os.environ["GCP_PROJECT"]
    client = bigquery.Client(project=project, location="US")
    for source in SOURCES:
        load_source(client, f"{project}.earthquakes", source)


if __name__ == "__main__":
    sys.exit(main())
