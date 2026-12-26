from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from mdr.__main__ import run
from mdr.checks import check_consumer, check_record
from mdr.probe import CELLS, EVERYONE, Probe, cells
from mdr.records import Consumer, load_record

ROOT = Path(__file__).parents[1]
TODAY = date(2026, 12, 26)
SQL = (ROOT / "metrics/active_customers.sql").read_text()


@pytest.fixture(scope="module")
def record():
    return load_record(ROOT / "decisions/0001-active-customer.yaml")


@pytest.fixture(scope="module")
def probes():
    return Probe("active_customers", SQL), Probe("active_customers", SQL, rows_per_customer=2)


def ask(sql, record, probes, title="active customers"):
    return check_consumer(Consumer("x", "agent", title, sql), record, *probes)


def test_sample_repository():
    levels = {f.subject: (f.level, f.rule) for f in run(ROOT, TODAY)}
    assert levels == {
        "MDR-0001": ("OK", ""),
        "board-overview": ("OK", ""),
        "loyalty-board": ("BLOCK", "USE-02"),
        "churn-features": ("WARN", "USE-01"),
        "sales-agent/q1": ("BLOCK", "USE-02"),
        "sales-agent/q2": ("OK", ""),
        "sales-agent/q3": ("BLOCK", "USE-03"),
    }


def test_every_cell_has_a_unique_weight(probes):
    assert probes[0].total("SELECT COUNT(*) FROM customers") == EVERYONE
    for i in range(len(CELLS)):
        assert cells(2 ** i) == {i}


def test_same_meaning_different_sql_is_recognised(record, probes):
    sql = """SELECT COUNT(*) FROM customers c WHERE EXISTS (
             SELECT 1 FROM purchases p WHERE p.customer_id = c.customer_id
             AND NOT p.returned AND p.purchase_date > CURRENT_DATE - INTERVAL 12 MONTH)"""
    assert ask(sql, record, probes)[0].rule == "USE-01"


def test_unknown_definition_is_described(record, probes):
    sql = "SELECT COUNT(DISTINCT customer_id) FROM purchases WHERE NOT returned AND purchase_date > CURRENT_DATE - INTERVAL 180 DAY"
    finding = ask(sql, record, probes)[0]
    assert finding.rule == "USE-03" and "misses customers with last kept purchase: 181-365 days ago" in finding.message
    assert "counts rows" not in finding.message


def test_fanout_is_reported(record, probes):
    sql = "SELECT COUNT(customer_id) FROM purchases WHERE NOT returned AND purchase_date > CURRENT_DATE - INTERVAL 180 DAY"
    assert "counts rows" in ask(sql, record, probes)[0].message


def test_another_name_is_not_governed(record, probes):
    assert ask("SELECT COUNT(*) AS members FROM customers", record, probes, title="Members") == []


def test_inactive_customers_do_not_trigger_the_term(record, probes):
    assert ask("SELECT COUNT(*) AS n FROM customers", record, probes, title="Inactive customers") == []


@pytest.mark.parametrize("change, rule", [
    ({"owner": "Data team"}, "REC-01"),
    ({"review_by": None}, "REC-02"),
    ({"review_by": date(2026, 1, 1)}, "REC-02"),
])
def test_record_rules(record, probes, change, rule):
    assert check_record(replace(record, **change), probes[0], TODAY)[0].rule == rule


def test_rejection_needs_a_reason(record, probes):
    bad = replace(record, rejected=(replace(record.rejected[0], reason=""),))
    assert check_record(bad, probes[0], TODAY)[0].rule == "REC-03"


def test_indistinguishable_definitions_block(record, probes):
    bad = replace(record, rejected=(replace(record.rejected[0], sql=record.canonical.sql),))
    assert check_record(bad, probes[0], TODAY)[0].rule == "REC-04"


@pytest.mark.parametrize("old, new", [("NOT p.returned", "TRUE"), ("12 MONTH", "24 MONTH"), ("12 MONTH", "6 MONTH")])
def test_metric_changed_without_a_decision(record, old, new):
    drifted = Probe("active_customers", SQL.replace(old, new))
    assert check_record(record, drifted, TODAY)[0].rule == "REC-05"
