# Run the audit and keep a dated Markdown report. Exit code 1 means at least one BLOCK finding.
param([string]$Inventory = "inventory/frasohome_agents.yaml")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force -Path reports | Out-Null
$report = "reports/agent-audit-$(Get-Date -Format yyyy-MM-dd).md"
agent-audit check $Inventory --format markdown | Out-File -Encoding utf8 $report
$status = $LASTEXITCODE
agent-audit check $Inventory
Write-Host "Report written to $report"
exit $status
