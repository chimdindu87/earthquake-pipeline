# Earthquake pipeline

The data behind *Earthquakes of a Century*. Once a day it saves a copy of two public sources, so we can see how the count of people killed changes over time.

| Source | What it gives us |
| --- | --- |
| [NOAA Significant Earthquake Database](https://www.ncei.noaa.gov/products/natural-hazards/tsunamis-earthquakes-volcanoes/earthquakes) | Deaths, injuries and damage, back to 1921 |
| [USGS earthquake catalog](https://earthquake.usgs.gov/fdsnws/event/1/) | Every magnitude 5 or higher earthquake in the last 30 days |

## How it works

`capture.py` runs every day on GitHub.

- A copy is saved in `data/raw` only when something changed.
- Every run is listed in `data/runs.csv`, including the ones that failed.
- If NOAA's list suddenly shrinks by more than 2%, nothing is saved and the run fails, so a person can look.
- If one source is down, the other is still saved.

Run it yourself with `python capture.py`. It needs Python 3.9 or newer and nothing else.

## Next

Clean, match and check the copies with dbt in BigQuery, then feed the app.
