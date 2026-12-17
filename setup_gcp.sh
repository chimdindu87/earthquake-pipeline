#!/usr/bin/env bash
# One-time setup, run by the project owner in Google Cloud Shell.
#
# It lets this repo's nightly run write to one BigQuery dataset, and nothing else.
# No key or password is created. Safe to run again: it skips what already exists.
set -euo pipefail

PROJECT="${1:-vsadata}"
DATASET="earthquakes"
LOCATION="US"
REPO_ID="1499940059" # github.com/chimdindu87/earthquake-pipeline. The number can't be reused if the name changes hands
ROBOT="earthquake-pipeline"
POOL="github"
PROVIDER="earthquake-pipeline"
EMAIL="$ROBOT@$PROJECT.iam.gserviceaccount.com"

say() { printf '\n\033[1m%s\033[0m\n' "$1"; }

main() {
  say "Checking who you are"
  echo "Signed in as $(gcloud config get-value account 2>/dev/null)"
  NUMBER="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
  echo "Project $PROJECT, number $NUMBER"

  say "1 of 5  Turning on the services we need"
  gcloud services enable bigquery.googleapis.com iam.googleapis.com iamcredentials.googleapis.com \
    sts.googleapis.com cloudresourcemanager.googleapis.com --project="$PROJECT"

  say "2 of 5  Creating the dataset $DATASET"
  if bq --project_id="$PROJECT" show "$PROJECT:$DATASET" >/dev/null 2>&1; then
    echo "Already there"
  else
    bq --project_id="$PROJECT" --location="$LOCATION" mk --dataset \
      --description="Earthquakes of a Century: daily copies of NOAA and USGS" "$PROJECT:$DATASET"
  fi

  say "3 of 5  Creating the robot account"
  if gcloud iam service-accounts describe "$EMAIL" --project="$PROJECT" >/dev/null 2>&1; then
    echo "Already there"
  else
    gcloud iam service-accounts create "$ROBOT" --project="$PROJECT" --display-name="Earthquake pipeline (GitHub)"
    sleep 15 # Google needs a moment before a new account can be given access
  fi

  say "4 of 5  Giving it access to run jobs, and to write to $DATASET only"
  gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$EMAIL" \
    --role="roles/bigquery.jobUser" --condition=None --quiet >/dev/null
  bq --project_id="$PROJECT" --location="$LOCATION" query --quiet --use_legacy_sql=false \
    "GRANT \`roles/bigquery.dataEditor\` ON SCHEMA \`$PROJECT\`.$DATASET TO 'serviceAccount:$EMAIL'"

  say "5 of 5  Letting the GitHub repo use it, from its main branch only"
  if ! gcloud iam workload-identity-pools describe "$POOL" --project="$PROJECT" --location=global >/dev/null 2>&1; then
    gcloud iam workload-identity-pools create "$POOL" --project="$PROJECT" --location=global --display-name="GitHub"
  fi
  if ! gcloud iam workload-identity-pools providers describe "$PROVIDER" --project="$PROJECT" --location=global \
    --workload-identity-pool="$POOL" >/dev/null 2>&1; then
    gcloud iam workload-identity-pools providers create-oidc "$PROVIDER" --project="$PROJECT" --location=global \
      --workload-identity-pool="$POOL" --display-name="Earthquake pipeline repo" \
      --issuer-uri="https://token.actions.githubusercontent.com" \
      --attribute-mapping="google.subject=assertion.sub,attribute.repository_id=assertion.repository_id,attribute.ref=assertion.ref" \
      --attribute-condition="assertion.repository_id == '$REPO_ID' && assertion.ref == 'refs/heads/main'"
  fi
  gcloud iam service-accounts add-iam-policy-binding "$EMAIL" --project="$PROJECT" \
    --role="roles/iam.workloadIdentityUser" --quiet \
    --member="principalSet://iam.googleapis.com/projects/$NUMBER/locations/global/workloadIdentityPools/$POOL/attribute.repository_id/$REPO_ID" >/dev/null

  say "Done. Send Claude these two lines (they are not secrets):"
  echo "project number: $NUMBER"
  echo "billing on: $(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null || echo unknown)"
}

main # everything sits in a function so a half-finished download never runs
