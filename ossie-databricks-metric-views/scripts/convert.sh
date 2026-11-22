#!/usr/bin/env bash
# Run the Apache Ossie reference converter for Databricks on the FraSoHome model.
# Writes build/metric_views/<dataset>.yaml (one metric view per Ossie dataset) and
# build/frasohome_sales.ossie.yaml (the model rewritten to read those views).
# Needs git and uv (https://docs.astral.sh/uv/). Nothing here talks to Databricks.
set -euo pipefail

CATALOG="${DATABRICKS_CATALOG:-main}"
SCHEMA="${DATABRICKS_SCHEMA:-frasohome_semantics}"
CONVERTERS_REF="${OSSIE_CONVERTERS_REF:-62a61ba}"   # commit the article was written against
HERE="$(cd "$(dirname "$0")/.." && pwd)"
VENDOR="$HERE/.vendor/ossie-converters"

if [ ! -d "$VENDOR" ]; then
  git clone --quiet https://github.com/apache/ossie-converters.git "$VENDOR"
fi
git -C "$VENDOR" fetch --quiet origin
git -C "$VENDOR" checkout --quiet "$CONVERTERS_REF"
git -C "$VENDOR" submodule update --init --quiet

cd "$VENDOR/databricks"
uv sync --locked --no-dev --quiet
uv run --no-sync ossie-databricks deploy "$HERE/ossie/frasohome_sales.ossie.yaml" \
  -o "$HERE/build" --catalog "$CATALOG" --schema "$SCHEMA" --overwrite
echo "Wrote $HERE/build. Warnings, if any, were printed above as [CODE] at <path>: <message>."
