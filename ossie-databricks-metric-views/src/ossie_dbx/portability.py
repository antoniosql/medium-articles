"""What happens to each object of an Ossie model when it travels to Databricks and to Fabric.

This is a reading aid, not a converter. The rules mirror two documented behaviours, as of
November 2026:

* Databricks: the reference converter in apache/ossie-converters (``databricks/``, commit
  62a61ba). ``deploy`` turns every dataset into one metric view, fields into dimensions and
  dataset-scoped metrics into measures. A metric with no SQL expression gets no measure.
  Relationships and model-scoped metrics stay in the Ossie file.
* Fabric: semantic views (preview), per Microsoft Learn. Only ``version: 0.2.0.dev0`` is
  accepted, metrics are published only from their DAX dialect, and ``fields``,
  ``primary_key`` and ``ai_context`` are skipped with a warning.

Run the real converter (``scripts/convert.sh``) for the authoritative answer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Dialects the Ossie validator can parse as SQL (apache/ossie, validation/validate.py).
SQL_DIALECTS = {
    "ANSI_SQL",
    "OSSIE_SQL_2026",
    "SNOWFLAKE",
    "DATABRICKS",
    "BIGQUERY",
    "TRINO",
    "CLICKHOUSE",
    "POSTGRES",
    "REDSHIFT",
}
CONVERTER_SPEC_VERSION = "0.3.0.dev0"
FABRIC_SPEC_VERSION = "0.2.0.dev0"


@dataclass(frozen=True)
class Outcome:
    obj: str
    scope: str
    has_sql: bool
    has_dax: bool
    databricks: str
    fabric: str


def _dialects(expression: dict[str, Any]) -> set[str]:
    return {entry["dialect"] for entry in expression.get("dialects") or []}


def _has_sql(expression: dict[str, Any]) -> bool:
    return bool(expression.get("sql")) or bool(_dialects(expression) & SQL_DIALECTS)


def _has_dax(expression: dict[str, Any]) -> bool:
    return "DAX" in _dialects(expression)


def _fabric_metric(has_dax: bool, scope: str) -> str:
    if not has_dax:
        return "omitted: no DAX dialect"
    if scope == "dataset":
        return "DAX measure (dataset scope not documented by Fabric)"
    return "DAX measure"


def metric_outcomes(model: dict[str, Any]) -> list[Outcome]:
    rows: list[Outcome] = []
    for dataset in model.get("datasets") or []:
        for metric in dataset.get("metrics") or []:
            sql, dax = _has_sql(metric["expression"]), _has_dax(metric["expression"])
            rows.append(
                Outcome(
                    obj=f"{dataset['name']}.{metric['name']}",
                    scope="dataset",
                    has_sql=sql,
                    has_dax=dax,
                    databricks="measure" if sql else "dropped: no SQL expression",
                    fabric=_fabric_metric(dax, "dataset"),
                )
            )
    for metric in model.get("metrics") or []:
        sql, dax = _has_sql(metric["expression"]), _has_dax(metric["expression"])
        rows.append(
            Outcome(
                obj=metric["name"],
                scope="model",
                has_sql=sql,
                has_dax=dax,
                databricks="stays in the Ossie file",
                fabric=_fabric_metric(dax, "model"),
            )
        )
    for rel in model.get("relationships") or []:
        rows.append(
            Outcome(
                obj=rel["name"],
                scope="relationship",
                has_sql=False,
                has_dax=False,
                databricks="stays in the Ossie file (see `ossie-dbx relationships`)",
                fabric=("relationship" if len(rel["from_columns"]) == 1 else "publish fails: multi-column"),
            )
        )
    return rows


def version_findings(model: dict[str, Any]) -> list[str]:
    version = str(model.get("version"))
    findings = []
    if version != CONVERTER_SPEC_VERSION:
        findings.append(
            f"version {version}: the reference converters validate against {CONVERTER_SPEC_VERSION}"
        )
    if version != FABRIC_SPEC_VERSION:
        findings.append(f"version {version}: Fabric semantic views publish only {FABRIC_SPEC_VERSION}")
    return findings


def render(model: dict[str, Any]) -> str:
    rows = metric_outcomes(model)
    header = ("object", "scope", "SQL", "DAX", "Databricks", "Fabric")
    table = [header] + [
        (
            r.obj,
            r.scope,
            "yes" if r.has_sql else "no",
            "yes" if r.has_dax else "no",
            r.databricks,
            r.fabric,
        )
        for r in rows
    ]
    widths = [max(len(row[i]) for row in table) for i in range(len(header))]
    lines = ["  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)) for row in table]
    lines.insert(1, "  ".join("-" * w for w in widths))
    findings = version_findings(model)
    if findings:
        lines += ["", "Version:"] + [f"  - {f}" for f in findings]
    return "\n".join(lines)
