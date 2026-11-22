"""The three legitimate "net sales" figures of FraSoHome, computed from the raw CSV.

No Databricks needed: this is the number the metric view has to reproduce.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


CENT = Decimal("0.01")


def _amount(value: str) -> Decimal:
    return Decimal(value) if value else Decimal("0")


def _cents(value: Decimal) -> Decimal:
    """The CSV carries float noise (12.349999...); totals are reported to the cent."""
    return value.quantize(CENT)


@dataclass(frozen=True)
class NetSalesFigures:
    rows: int
    gross_sales: Decimal
    returns_amount: Decimal
    signed_amount: Decimal
    negative_sale_lines: int

    @property
    def net_sales(self) -> Decimal:
        return self.gross_sales - self.returns_amount


def net_sales_figures(path: Path = DATA / "fact_transacciones.csv") -> NetSalesFigures:
    gross = returns = signed = Decimal("0")
    negative = rows = 0
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rows += 1
            amount = _amount(row["importe_abs_num"])
            signed += _amount(row["importe_signed_num"])
            if row["tipo_movimiento"] == "VENTA":
                gross += amount
                if _amount(row["importe_signed_num"]) < 0:
                    negative += 1
            elif row["tipo_movimiento"] == "DEVOLUCION":
                returns += amount
    return NetSalesFigures(rows, _cents(gross), _cents(returns), _cents(signed), negative)


def net_sales_by_year(path: Path = DATA / "fact_transacciones.csv") -> dict[str, Decimal]:
    totals: dict[str, Decimal] = defaultdict(Decimal)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            year = row["fecha_movimiento"][:4] or "(no date)"
            amount = _amount(row["importe_abs_num"])
            if row["tipo_movimiento"] == "VENTA":
                totals[year] += amount
            elif row["tipo_movimiento"] == "DEVOLUCION":
                totals[year] -= amount
    return {year: _cents(value) for year, value in sorted(totals.items())}


def render() -> str:
    f = net_sales_figures()
    lines = [
        f"Movements                     : {f.rows}",
        f"1. Gross sales (sale lines)    : {f.gross_sales:,.2f}",
        f"2. Net sales (gross - returns) : {f.net_sales:,.2f}   <- the official definition",
        f"3. Sum of signed amount        : {f.signed_amount:,.2f}",
        f"   Sale lines with a negative amount: {f.negative_sale_lines}",
        "",
        "Net sales by year (gross - returns):",
    ]
    lines += [f"   {year:<10} {value:>14,.2f}" for year, value in net_sales_by_year().items()]
    return "\n".join(lines)
