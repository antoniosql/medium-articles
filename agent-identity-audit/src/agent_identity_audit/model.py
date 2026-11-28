"""Inventory model: one record per unattended agent, loaded from YAML."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

ACCESS_PATTERNS = ("inherited_user", "on_behalf_of", "autonomous", "agent_user", "api_key")
OWNER_STATUSES = ("active", "left", "unknown")
FLAG_SOURCES = ("config", "content", "none")


@dataclass(frozen=True)
class Action:
    name: str
    reversible: bool
    requires_approval: bool


@dataclass(frozen=True)
class Agent:
    id: str
    description: str = ""
    platform: str = ""
    schedule: str = ""
    access_pattern: str | None = None
    runs_as: str | None = None
    identity: str | None = None
    also_registered_as: tuple[str, ...] = ()
    owner: str | None = None
    owner_status: str = "unknown"
    permissions_granted: frozenset[str] = frozenset()
    permissions_needed: frozenset[str] = frozenset()
    actions: tuple[Action, ...] = ()
    approval_waiver: str | None = None
    delegation_reason: str | None = None
    logs_permission_used: bool = False
    spend_cap_eur: float | None = None
    unattended_flag_source: str = "none"

    @property
    def excess_permissions(self) -> frozenset[str]:
        return self.permissions_granted - self.permissions_needed


@dataclass(frozen=True)
class Inventory:
    company: str
    reviewed: str
    agents: tuple[Agent, ...] = field(default_factory=tuple)


class InventoryError(ValueError):
    """Raised when the inventory file cannot be read as an agent inventory."""


def _agent_from_dict(raw: dict) -> Agent:
    if "id" not in raw:
        raise InventoryError(f"agent without id: {raw!r}")
    pattern = raw.get("access_pattern")
    if pattern is not None and pattern not in ACCESS_PATTERNS:
        raise InventoryError(f"{raw['id']}: unknown access_pattern {pattern!r}, expected one of {ACCESS_PATTERNS}")
    status = raw.get("owner_status", "unknown")
    if status not in OWNER_STATUSES:
        raise InventoryError(f"{raw['id']}: unknown owner_status {status!r}")
    flag = raw.get("unattended_flag_source", "none")
    if flag not in FLAG_SOURCES:
        raise InventoryError(f"{raw['id']}: unknown unattended_flag_source {flag!r}")
    actions = tuple(
        Action(
            name=str(a["name"]),
            reversible=bool(a.get("reversible", False)),
            requires_approval=bool(a.get("requires_approval", False)),
        )
        for a in raw.get("actions") or []
    )
    cap = raw.get("spend_cap_eur")
    return Agent(
        id=str(raw["id"]),
        description=raw.get("description", ""),
        platform=raw.get("platform", ""),
        schedule=str(raw.get("schedule", "")),
        access_pattern=pattern,
        runs_as=raw.get("runs_as"),
        identity=raw.get("identity"),
        also_registered_as=tuple(raw.get("also_registered_as") or ()),
        owner=raw.get("owner"),
        owner_status=status,
        permissions_granted=frozenset(raw.get("permissions_granted") or ()),
        permissions_needed=frozenset(raw.get("permissions_needed") or ()),
        actions=actions,
        approval_waiver=raw.get("approval_waiver"),
        delegation_reason=raw.get("delegation_reason"),
        logs_permission_used=bool(raw.get("logs_permission_used", False)),
        spend_cap_eur=float(cap) if cap is not None else None,
        unattended_flag_source=flag,
    )


def load_inventory(path: str | Path) -> Inventory:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "agents" not in data:
        raise InventoryError(f"{path}: expected a mapping with an 'agents' list")
    agents = tuple(_agent_from_dict(a) for a in data["agents"])
    ids = [a.id for a in agents]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        raise InventoryError(f"duplicate agent ids: {sorted(duplicates)}")
    return Inventory(company=str(data.get("company", "")), reviewed=str(data.get("reviewed", "")), agents=agents)
