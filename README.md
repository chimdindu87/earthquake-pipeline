# Earthquake pipeline

The data behind *Earthquakes of a Century*. Once a day it saves a copy of two public sources, so we can see how the count of people killed changes over time.

| Source | What it gives us |
| --- | --- |
| [NOAA Significant Earthquake Database](https://www.ncei.noaa.gov/products/natural-hazards/tsunamis-earthquakes-volcanoes/earthquakes) | Deaths, injuries and damage, back to 1921 |
| [USGS earthquake catalog](https://earthquake.usgs.gov/fdsnws/event/1/) | Every magnitude 4 or higher earthquake: the last 30 days each night, plus a one-time load back to 1921 |

## How it works

`capture.py` runs every day on GitHub.

- A copy is saved in `data/raw` only when something changed.
- Every run is listed in `data/runs.csv`, including the ones that failed.
- If NOAA's list suddenly shrinks by more than 2%, nothing is saved and the run fails, so a person can look.
- If one source is down, the other is still saved.

`load.py` then loads the copies into BigQuery, one row per earthquake per copy, with the original record untouched. GitHub signs in to Google without a stored key. `setup_gcp.sh` is the one-time setup for that.

dbt then turns the raw copies into clean tables and tests them. The SQL is in `models`, and the tests are in `checks`. If a test fails, the run fails.

## Fire drill

`drill.py` plants nine kinds of bad data in a copy, one at a time, and reports which ones the checks catch. The real tables are never touched. Run it from the Actions tab after changing a check. Its last job is meant to fail, because that is the alarm.

Run the save yourself with `python capture.py`. It needs Python 3.9 or newer and nothing else.

## The app

The app is in `docs`, as plain HTML and JavaScript. `export_app.py` rewrites its data file each night, but only if every check passed. `pages.yml` then publishes the folder to GitHub Pages:

https://chimdindu87.github.io/earthquake-pipeline/

It uses [D3](https://d3js.org) (ISC licence), [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) (MIT) and the Saira and Saira Stencil One fonts (SIL Open Font License).

Designed by Chimdi Nwosu, VizSight Analytics.
