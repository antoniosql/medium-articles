"""A synthetic customer base in which every possible definition returns a different number.

Customers are split into cells, one per combination of the attributes a definition can use.
Cell number i holds 2**i customers, so the total a query returns, read in binary, says exactly
which cells it counted.
"""
from __future__ import annotations

from datetime import date, timedelta
from itertools import product

import duckdb
import sqlglot
from sqlglot import exp

AS_OF = date(2026, 12, 1)
ATTRIBUTES = ("membership", "last kept purchase", "returned purchase in 12 months")
CELLS = list(product(
    ("in force", "expired"),
    ("0-180 days ago", "181-365 days ago", "over a year ago", "none"),
    ("yes", "no"),
))
DAYS_AGO = {"0-180 days ago": 60, "181-365 days ago": 270, "over a year ago": 500}
EVERYONE = 2 ** len(CELLS) - 1


def freeze(sql: str) -> str:
    """Pin CURRENT_DATE to the probe's date, so a result never depends on the day it runs."""
    tree = sqlglot.parse_one(sql, read="duckdb")
    pinned = tree.transform(
        lambda n: sqlglot.parse_one(f"DATE '{AS_OF}'", read="duckdb") if isinstance(n, exp.CurrentDate) else n
    )
    return pinned.sql(dialect="duckdb")


class Probe:
    def __init__(self, metric: str, metric_sql: str, rows_per_customer: int = 1):
        self.db = duckdb.connect()
        self.db.execute("CREATE TABLE customers (customer_id INT, region TEXT, membership_end DATE)")
        self.db.execute("CREATE TABLE purchases (customer_id INT, purchase_date DATE, returned BOOLEAN)")
        customers, purchases = [], []
        for i, (membership, kept, returned) in enumerate(CELLS):
            for customer in range(2 ** i, 2 ** (i + 1)):
                end = AS_OF + timedelta(days=200 if membership == "in force" else -200)
                customers.append((customer, ("North", "South")[customer % 2], end))
                if kept != "none":
                    day = AS_OF - timedelta(days=DAYS_AGO[kept])
                    purchases += [(customer, day, False)] * rows_per_customer
                if returned == "yes":
                    purchases += [(customer, AS_OF - timedelta(days=60), True)] * rows_per_customer
        for table, rows in (("customers", customers), ("purchases", purchases)):
            width = len(rows[0])
            columns = ", ".join(f"unnest(${n + 1})" for n in range(width))
            self.db.execute(f"INSERT INTO {table} SELECT {columns}", [list(c) for c in zip(*rows)])
        self.db.execute(f'CREATE VIEW "{metric}" AS {freeze(metric_sql)}')

    def population(self, sql: str) -> int:
        """How many customers a definition (a query returning customer_id) selects."""
        return self.db.execute(f"SELECT COUNT(DISTINCT customer_id) FROM ({freeze(sql)})").fetchone()[0]

    def total(self, sql: str) -> int:
        """The figure a consumer shows: its last column, added up over its groups."""
        return int(sum(row[-1] for row in self.db.execute(freeze(sql)).fetchall()))


def cells(total: int) -> set[int]:
    return {i for i in range(len(CELLS)) if total >> i & 1}


def describe(group: set[int]) -> str:
    """What the customers in these cells have in common."""
    shared = [
        f"{name}: {CELLS[min(group)][a]}"
        for a, name in enumerate(ATTRIBUTES)
        if len({CELLS[i][a] for i in group}) == 1
    ]
    return ", ".join(shared) or "a mix of customers"
