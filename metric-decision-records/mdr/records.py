"""Load metric decision records and the queries that use the governed terms."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Definition:
    name: str
    meaning: str
    sql: str
    reason: str
    use_instead: str = ""


@dataclass(frozen=True)
class Record:
    id: str
    terms: tuple[str, ...]
    status: str
    owner: str
    decided_on: date | None
    review_by: date | None
    metric: str
    canonical: Definition
    rejected: tuple[Definition, ...]


@dataclass(frozen=True)
class Consumer:
    id: str
    kind: str
    title: str
    sql: str


def normalise(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text).strip().lower()


def load_record(path: Path) -> Record:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    canonical = raw["canonical"]
    return Record(
        id=raw["id"],
        terms=tuple(normalise(t) for t in [raw["term"], *raw.get("also_known_as", [])]),
        status=raw["status"],
        owner=raw.get("owner") or "",
        decided_on=raw.get("decided_on"),
        review_by=raw.get("review_by"),
        metric=canonical["metric"],
        canonical=Definition(canonical["name"], canonical["meaning"], canonical["sql"], canonical.get("why", "")),
        rejected=tuple(
            Definition(d["name"], d["meaning"], d["sql"], d.get("why_not") or "", d.get("use_instead", ""))
            for d in raw.get("rejected", [])
        ),
    )


def load_consumers(folder: Path) -> list[Consumer]:
    consumers = [
        Consumer(c["id"], c["kind"], c["title"], (folder / c["file"]).read_text(encoding="utf-8"))
        for c in yaml.safe_load((folder / "consumers.yaml").read_text(encoding="utf-8"))
    ]
    log = folder / "agent_queries.jsonl"
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                consumers.append(Consumer(q["id"], "agent", q["question"], q["sql"]))
    return consumers
