"""The rules. Each one returns findings; a BLOCK fails the build."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import sqlglot
from sqlglot import exp

from .probe import EVERYONE, Probe, cells, describe
from .records import Consumer, Record, normalise


@dataclass(frozen=True)
class Finding:
    subject: str
    level: str      # BLOCK | WARN | OK
    rule: str
    message: str


def check_record(record: Record, probe: Probe, today: date) -> list[Finding]:
    found = []
    if "@" not in record.owner:
        found.append(Finding(record.id, "BLOCK", "REC-01", "No named person owns this definition."))
    if not record.decided_on or not record.review_by:
        found.append(Finding(record.id, "BLOCK", "REC-02", "Decision date or review date is missing."))
    elif record.review_by < today:
        found.append(Finding(record.id, "WARN", "REC-02", f"Review was due on {record.review_by}. Ask {record.owner}."))
    for d in record.rejected:
        if not d.reason:
            found.append(Finding(record.id, "BLOCK", "REC-03", f"'{d.name}' was rejected without a reason."))
    seen: dict[int, str] = {}
    for d in (record.canonical, *record.rejected):
        size = probe.population(d.sql)
        if size in seen:
            found.append(Finding(record.id, "BLOCK", "REC-04", f"The probe cannot tell '{d.name}' from '{seen[size]}'."))
        seen.setdefault(size, d.name)
    live = probe.population(f'SELECT customer_id FROM "{record.metric}"')
    if live != probe.population(record.canonical.sql):
        found.append(Finding(record.id, "BLOCK", "REC-05", f"Metric '{record.metric}' no longer computes what was decided."))
    return found or [Finding(record.id, "OK", "", f"'{record.terms[0]}' = {record.canonical.meaning}")]


def uses_term(consumer: Consumer, record: Record) -> bool:
    tree = sqlglot.parse_one(consumer.sql, read="duckdb")
    labels = [consumer.title, *(e.alias_or_name for e in tree.selects)]
    return any(f" {term} " in f" {normalise(label)} " for label in labels for term in record.terms)


def check_consumer(consumer: Consumer, record: Record, probe: Probe, fanout: Probe) -> list[Finding]:
    if not uses_term(consumer, record):
        return []
    tables = {t.name for t in sqlglot.parse_one(consumer.sql, read="duckdb").find_all(exp.Table)}
    if record.metric in tables:
        return [Finding(consumer.id, "OK", "", f"Reads {record.metric} ({record.id}).")]

    total = probe.total(consumer.sql)
    rows = " It also counts rows, not customers." if fanout.total(consumer.sql) != total else ""
    canonical = probe.population(record.canonical.sql)
    if total == canonical:
        return [Finding(consumer.id, "WARN", "USE-01", f"Right today, but it is a copy. Read {record.metric} instead.{rows}")]
    for d in record.rejected:
        if total == probe.population(d.sql):
            return [Finding(consumer.id, "BLOCK", "USE-02", f"Uses '{d.name}', rejected in {record.id}: {d.reason} {d.use_instead}{rows}")]
    if not 0 <= total <= EVERYONE:
        return [Finding(consumer.id, "BLOCK", "USE-03", f"Unknown definition; the probe cannot decode it.{rows}")]
    extra, missing = cells(total) - cells(canonical), cells(canonical) - cells(total)
    parts = [f"{verb} customers with {describe(group)}" for verb, group in (("adds", extra), ("misses", missing)) if group]
    return [Finding(consumer.id, "BLOCK", "USE-03", f"A definition nobody decided: {'; '.join(parts)}.{rows}")]
