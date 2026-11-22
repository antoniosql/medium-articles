"""Deploy the FraSoHome demo to a Databricks workspace and check the numbers.

Needs a Unity Catalog workspace, a SQL warehouse and authentication that the Databricks SDK
understands (``databricks auth login``, or DATABRICKS_HOST and DATABRICKS_TOKEN).
Metric view YAML 1.1 needs a SQL warehouse or Databricks Runtime 17.3+; relationships between
metric views (Beta) need a SQL warehouse or Runtime 19+.
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

import yaml

from ossie_dbx.relationships import relationship_statements

ROOT = Path(__file__).resolve().parents[2]
CSV_FILES = ("fact_transacciones.csv", "productos.csv", "tiendas.csv")


def _client():
    from databricks.sdk import WorkspaceClient  # imported lazily: offline commands do not need it

    return WorkspaceClient()


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _fill(text: str, catalog: str, schema: str, volume: str) -> str:
    return text.replace("__CATALOG__", catalog).replace("__SCHEMA__", schema).replace("__VOLUME__", volume)


def split_statements(sql: str) -> list[tuple[str, str]]:
    """``(name, statement)`` pairs. A ``-- name: x`` comment names the statement after it."""
    out, name, buffer = [], "", []
    for line in sql.splitlines():
        match = re.match(r"\s*--\s*name:\s*(\w+)", line)
        if match:
            name = match.group(1)
            continue
        if line.strip().startswith("--") and not buffer:
            continue
        buffer.append(line)
        if line.rstrip().endswith(";"):
            statement = "\n".join(buffer).strip().rstrip(";")
            if statement:
                out.append((name, statement))
            name, buffer = "", []
    return out


def create_metric_view_sql(name: str, yaml_text: str) -> str:
    body = "\n".join(line for line in yaml_text.splitlines() if not line.startswith("#"))
    return f"CREATE OR REPLACE VIEW {name}\nWITH METRICS\nLANGUAGE YAML\nAS $$\n{body}\n$$"


class Runner:
    def __init__(self, warehouse_id: str, dry_run: bool = False):
        self.warehouse_id = warehouse_id
        self.dry_run = dry_run
        self.client = None if dry_run else _client()

    def run(self, statement: str) -> list[list[str]]:
        if self.dry_run:
            print(statement + ";\n")
            return []
        from databricks.sdk.service.sql import StatementState

        response = self.client.statement_execution.execute_statement(
            statement=statement, warehouse_id=self.warehouse_id, wait_timeout="50s"
        )
        response = self._wait(response)
        if response.status.state != StatementState.SUCCEEDED:
            raise RuntimeError(f"{response.status.state}: {response.status.error}\n{statement}")
        return (response.result.data_array or []) if response.result else []

    def _wait(self, response):
        import time

        from databricks.sdk.service.sql import StatementState

        while response.status.state in (StatementState.PENDING, StatementState.RUNNING):
            time.sleep(2)
            response = self.client.statement_execution.get_statement(response.statement_id)
        return response


def upload_csvs(runner: Runner, catalog: str, schema: str, volume: str) -> None:
    runner.run(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
    runner.run(f"CREATE VOLUME IF NOT EXISTS {catalog}.{schema}.{volume}")
    for name in CSV_FILES:
        target = f"/Volumes/{catalog}/{schema}/{volume}/{name}"
        if runner.dry_run:
            print(f"-- upload data/{name} -> {target}\n")
            continue
        with (ROOT / "data" / name).open("rb") as handle:
            runner.client.files.upload(target, handle, overwrite=True)


def deploy(
    warehouse_id: str,
    catalog: str,
    schema: str,
    volume: str = "landing",
    converter_output: Path | None = None,
    dry_run: bool = False,
) -> int:
    runner = Runner(warehouse_id, dry_run=dry_run)
    upload_csvs(runner, catalog, schema, volume)
    tables_sql = _fill(_read("sql/01_tables.sql"), catalog, schema, volume)
    for _, statement in split_statements(tables_sql):
        runner.run(statement)

    # Path B: the Databricks-native metric view (joins, windows, agent metadata).
    native = _fill(_read("metric_views/sales_mv.yaml"), catalog, schema, volume)
    runner.run(create_metric_view_sql(f"{catalog}.{schema}.sales_mv", native))

    # Path A: the metric views written by the Ossie converter, plus the relationships it leaves out.
    if converter_output:
        for path in sorted((converter_output / "metric_views").glob("*.yaml")):
            name = f"{catalog}.{schema}.{path.stem}"
            view_sql = create_metric_view_sql(name, path.read_text(encoding="utf-8"))
            runner.run(view_sql)
        model = yaml.safe_load(_read("ossie/frasohome_sales.ossie.yaml"))
        for statement in relationship_statements(model, catalog, schema):
            runner.run(statement.rstrip(";"))

    if dry_run:
        return 0
    return check(runner, catalog, schema, volume)


def check(runner: Runner, catalog: str, schema: str, volume: str) -> int:
    checks = dict(split_statements(_fill(_read("sql/02_checks.sql"), catalog, schema, volume)))
    reference = runner.run(checks["reference"])[0]
    via_view = runner.run(checks["metric_view"])[0]
    failures = 0
    for i, name in enumerate(("gross_sales", "returns_amount", "net_sales")):
        a, b = Decimal(reference[i]), Decimal(via_view[i])
        ok = abs(a - b) < Decimal("0.01")
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {name:<15} plain SQL {a:>14,.2f}   metric view {b:>14,.2f}")
    print(f"INFO  signed_amount   plain SQL {Decimal(reference[3]):>14,.2f}   (not net sales)")
    for name in ("by_channel", "yoy_2025"):
        print(f"\n-- {name}")
        for row in runner.run(checks[name]):
            print("  ".join(str(cell) for cell in row))
    return 1 if failures else 0


def teardown(warehouse_id: str, catalog: str, schema: str, dry_run: bool = False) -> None:
    Runner(warehouse_id, dry_run=dry_run).run(f"DROP SCHEMA IF EXISTS {catalog}.{schema} CASCADE")
