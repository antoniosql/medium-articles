"""Ossie relationships as Unity Catalog relationships between metric views (Beta).

The reference converter keeps relationships in the Ossie file, because a metric view has no
relationship form. Databricks added relationships *between* metric views in Beta (Databricks
Runtime 19 or a SQL warehouse): metadata only, declared with ALTER VIEW, read by Genie and BI
tools to pick join paths. That is the closest Databricks object to an Ossie relationship.

This module writes those statements for the metric views produced by the converter's
``deploy`` verb (one metric view per dataset, named after the dataset).
"""

from __future__ import annotations

from typing import Any


def relationship_statements(model: dict[str, Any], catalog: str, schema: str) -> list[str]:
    statements = []
    for rel in model.get("relationships") or []:
        source = f"{catalog}.{schema}.{rel['from']}"
        target = f"{catalog}.{schema}.{rel['to']}"
        pairs = zip(rel["from_columns"], rel["to_columns"], strict=True)
        condition = " AND ".join(f"{rel['from']}.{a} = t.{b}" for a, b in pairs)
        statements.append(
            f"ALTER VIEW {source} ADD CONSTRAINT {rel['name']}\n"
            f"  MANY TO ONE RELATIONSHIP TO {target} AS t\n"
            f"  ON {condition};"
        )
    return statements
