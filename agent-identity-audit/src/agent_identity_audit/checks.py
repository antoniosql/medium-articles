"""Checks for unattended agents.

Each check encodes one rule from the article. A BLOCK finding should stop the agent from being
switched on (or from staying on); a WARN finding needs a written decision; INFO is context.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .model import Agent, Inventory


class Severity(str, Enum):
    BLOCK = "block"
    WARN = "warn"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {"block": 2, "warn": 1, "info": 0}[self.value]


@dataclass(frozen=True)
class Finding:
    agent_id: str
    rule: str
    severity: Severity
    message: str


# Who a Microsoft Entra Conditional Access policy has to target, by access pattern.
# Source: Microsoft Learn, "Conditional Access for agents" (checked November 2026): the policy
# applies to the subject of the token. In the on-behalf-of flow the subject is the user, so a
# policy that selects the agent identity does not cover those requests.
POLICY_TARGET = {
    "on_behalf_of": "the signed-in user (users and groups); policies on the agent identity do not apply",
    "autonomous": "the agent identity or its blueprint",
    "agent_user": "the agent's user account (Agents > agent users); user and agent-identity policies do not apply",
    "inherited_user": "the person whose session or credentials it uses; the platform never sees an agent",
    "api_key": "nobody: no identity-provider token is issued, so Conditional Access cannot evaluate it",
}


def policy_target(agent: Agent) -> str:
    if agent.access_pattern is None:
        return "unknown: access_pattern is missing"
    return POLICY_TARGET[agent.access_pattern]


def check_owner(agent: Agent) -> list[Finding]:
    if not agent.owner:
        return [Finding(agent.id, "OWNER-01", Severity.BLOCK, "No named owner: nobody answers for what it does.")]
    if agent.owner_status == "left":
        return [
            Finding(
                agent.id,
                "OWNER-02",
                Severity.BLOCK,
                f"Owner {agent.owner} has left. Reassign the agent or stop it; it must not keep running on a "
                "departed person's authority.",
            )
        ]
    if agent.owner_status == "unknown":
        return [Finding(agent.id, "OWNER-03", Severity.WARN, f"Owner {agent.owner} not confirmed as active.")]
    return []


def check_inventory_fields(agent: Agent) -> list[Finding]:
    missing = [name for name in ("access_pattern", "runs_as") if not getattr(agent, name)]
    if missing:
        return [Finding(agent.id, "INV-01", Severity.BLOCK, f"Inventory record incomplete: missing {missing}.")]
    return []


def check_identity(agent: Agent) -> list[Finding]:
    findings: list[Finding] = []
    pattern = agent.access_pattern
    if pattern == "inherited_user":
        findings.append(
            Finding(
                agent.id,
                "ID-01",
                Severity.BLOCK,
                f"Runs with {agent.runs_as}'s session: it can do everything that person can, and every policy, "
                "log and revocation sees the person, not the agent. Give it its own identity.",
            )
        )
    elif pattern == "api_key":
        findings.append(
            Finding(
                agent.id,
                "ID-02",
                Severity.BLOCK,
                "Static key: no token is issued, so Conditional Access cannot evaluate the call and nothing ties "
                "an action to an identity.",
            )
        )
    elif pattern == "on_behalf_of" and not agent.delegation_reason:
        findings.append(
            Finding(
                agent.id,
                "ID-03",
                Severity.WARN,
                "Acts on behalf of a user without a written reason. Delegate only when permissions on the data "
                "must follow the user; otherwise use the agent's own identity.",
            )
        )
    if pattern in ("autonomous", "on_behalf_of", "agent_user") and not agent.identity:
        findings.append(Finding(agent.id, "ID-04", Severity.WARN, f"Pattern {pattern} but no identity id recorded."))
    if agent.also_registered_as:
        findings.append(
            Finding(
                agent.id,
                "ID-05",
                Severity.WARN,
                f"Two identity models for one agent ({pattern} on {agent.platform or 'its platform'} and "
                f"{', '.join(agent.also_registered_as)}). Write down which one governs when they disagree.",
            )
        )
    return findings


def check_permissions(agent: Agent) -> list[Finding]:
    excess = sorted(agent.excess_permissions)
    if excess:
        return [Finding(agent.id, "PERM-01", Severity.WARN, f"Permissions the job does not need: {excess}.")]
    return []


def check_logging(agent: Agent) -> list[Finding]:
    if not agent.logs_permission_used:
        return [
            Finding(
                agent.id,
                "LOG-01",
                Severity.WARN,
                "Actions are not logged with the identity and permission used. You will know what happened, "
                "not under whose authority.",
            )
        ]
    return []


def check_actions(agent: Agent) -> list[Finding]:
    findings: list[Finding] = []
    for action in agent.actions:
        if action.reversible or action.requires_approval:
            continue
        if agent.approval_waiver:
            findings.append(
                Finding(agent.id, "ACT-01", Severity.INFO, f"{action.name} is irreversible; approval waived: "
                        f"{agent.approval_waiver}")
            )
        else:
            findings.append(
                Finding(
                    agent.id,
                    "ACT-01",
                    Severity.BLOCK,
                    f"{action.name} cannot be undone and runs without approval. Require a yes to that specific "
                    "action, or record a waiver with its reason.",
                )
            )
    reversible = [a for a in agent.actions if a.reversible]
    if reversible and all(a.requires_approval for a in reversible):
        findings.append(
            Finding(
                agent.id,
                "ACT-02",
                Severity.INFO,
                "Every reversible action asks for approval too. Approvals for everything become a reflex click.",
            )
        )
    return findings


def check_spend(agent: Agent) -> list[Finding]:
    if agent.spend_cap_eur is None:
        return [Finding(agent.id, "COST-01", Severity.WARN, "No spend cap per run or per day.")]
    return []


def check_unattended_flag(agent: Agent) -> list[Finding]:
    if agent.unattended_flag_source == "content":
        return [
            Finding(
                agent.id,
                "FLAG-01",
                Severity.BLOCK,
                "Decides it is unattended from content it reads. A planted line could switch off its approvals; "
                "that flag must come from configuration only.",
            )
        ]
    return []


CHECKS = (
    check_inventory_fields,
    check_owner,
    check_identity,
    check_permissions,
    check_logging,
    check_actions,
    check_spend,
    check_unattended_flag,
)


def audit_agent(agent: Agent) -> list[Finding]:
    findings: list[Finding] = []
    for check in CHECKS:
        findings.extend(check(agent))
    return findings


def audit(inventory: Inventory) -> list[Finding]:
    findings: list[Finding] = []
    for agent in inventory.agents:
        findings.extend(audit_agent(agent))
    return findings


def worst(findings: list[Finding]) -> Severity | None:
    if not findings:
        return None
    return max((f.severity for f in findings), key=lambda s: s.rank)
