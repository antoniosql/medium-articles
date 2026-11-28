#!/usr/bin/env bash
# Run the audit and keep a dated Markdown report. Exit code 1 means at least one BLOCK finding.
set -euo pipefail
cd "$(dirname "$0")/.."
INVENTORY="${1:-inventory/frasohome_agents.yaml}"
mkdir -p reports
REPORT="reports/agent-audit-$(date +%Y-%m-%d).md"
set +e
agent-audit check "$INVENTORY" --format markdown > "$REPORT"
STATUS=$?
set -e
agent-audit check "$INVENTORY"
echo "Report written to $REPORT"
exit $STATUS
