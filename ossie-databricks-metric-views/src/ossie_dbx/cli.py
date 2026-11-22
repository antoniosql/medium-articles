"""ossie-dbx: companion CLI for the article.

Offline:  figures | portability | relationships | deploy --dry-run
Online:   deploy | teardown   (Databricks workspace + SQL warehouse)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml

from ossie_dbx import deploy as deploy_mod
from ossie_dbx import figures, portability
from ossie_dbx.relationships import relationship_statements

MODEL = Path(__file__).resolve().parents[2] / "ossie" / "frasohome_sales.ossie.yaml"


def _model(path: str | None) -> dict:
    return yaml.safe_load(Path(path or MODEL).read_text(encoding="utf-8"))


def _target(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--catalog", default=os.getenv("DATABRICKS_CATALOG", "main"))
    parser.add_argument("--schema", default=os.getenv("DATABRICKS_SCHEMA", "frasohome_semantics"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ossie-dbx")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("figures", help="the three net sales figures, from the CSV")

    p = sub.add_parser("portability", help="what each Ossie object becomes in Databricks and Fabric")
    p.add_argument("--model")

    p = sub.add_parser("relationships", help="Ossie relationships as UC metric view relationships")
    p.add_argument("--model")
    _target(p)

    for name in ("deploy", "teardown"):
        p = sub.add_parser(name)
        _target(p)
        p.add_argument("--warehouse-id", default=os.getenv("DATABRICKS_WAREHOUSE_ID"))
        p.add_argument("--dry-run", action="store_true", help="print the SQL, touch nothing")
        if name == "deploy":
            p.add_argument("--volume", default="landing")
            p.add_argument(
                "--converter-output",
                type=Path,
                help="folder written by scripts/convert.sh (adds the Ossie path and its relationships)",
            )

    args = parser.parse_args(argv)
    if args.command == "figures":
        print(figures.render())
    elif args.command == "portability":
        print(portability.render(_model(args.model)))
    elif args.command == "relationships":
        print("\n\n".join(relationship_statements(_model(args.model), args.catalog, args.schema)))
    elif args.command in ("deploy", "teardown"):
        if not args.warehouse_id and not args.dry_run:
            parser.error("--warehouse-id or DATABRICKS_WAREHOUSE_ID is required")
        if args.command == "deploy":
            return deploy_mod.deploy(
                args.warehouse_id or "dry-run",
                args.catalog,
                args.schema,
                args.volume,
                args.converter_output,
                args.dry_run,
            )
        deploy_mod.teardown(args.warehouse_id or "dry-run", args.catalog, args.schema, args.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
