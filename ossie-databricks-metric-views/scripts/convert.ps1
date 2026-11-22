# Windows version of scripts/convert.sh. Needs git and uv.
$ErrorActionPreference = "Stop"
$Catalog = if ($env:DATABRICKS_CATALOG) { $env:DATABRICKS_CATALOG } else { "main" }
$Schema  = if ($env:DATABRICKS_SCHEMA)  { $env:DATABRICKS_SCHEMA }  else { "frasohome_semantics" }
$Ref     = if ($env:OSSIE_CONVERTERS_REF) { $env:OSSIE_CONVERTERS_REF } else { "62a61ba" }
$Here    = Resolve-Path (Join-Path $PSScriptRoot "..")
$Vendor  = Join-Path $Here ".vendor/ossie-converters"

if (-not (Test-Path $Vendor)) { git clone --quiet https://github.com/apache/ossie-converters.git $Vendor }
git -C $Vendor fetch --quiet origin
git -C $Vendor checkout --quiet $Ref
git -C $Vendor submodule update --init --quiet

Push-Location (Join-Path $Vendor "databricks")
try {
  uv sync --locked --no-dev --quiet
  uv run --no-sync ossie-databricks deploy (Join-Path $Here "ossie/frasohome_sales.ossie.yaml") `
    -o (Join-Path $Here "build") --catalog $Catalog --schema $Schema --overwrite
} finally { Pop-Location }
