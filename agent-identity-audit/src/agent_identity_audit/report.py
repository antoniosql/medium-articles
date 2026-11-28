"""Render audit results as plain text, Markdown or JSON."""

from __future__ import annotations

import json
from collections import Counter

from .checks import Finding, Severity, policy_target, worst
from .model import Inventory

ICON = {Severity.BLOCK: "BLOCK", Severity.WARN: "WARN ", Severity.INFO: "INFO "}


def summary(findings: list[Finding]) -> dict[str, int]:
    counts = Counter(f.severity.value for f in findings)
    return {s.value: counts.get(s.value, 0) for s in Severity}


def _by_agent(inventory: Inventory, findings: list[Finding]) -> dict[str, list[Finding]]:
    grouped: dict[str, list[Finding]] = {a.id: [] for a in inventory.agents}
    for f in findings:
        grouped[f.agent_id].append(f)
    return grouped


def render_text(inventory: Inventory, findings: list[Finding]) -> str:
    header = f"{inventory.company} · {len(inventory.agents)} unattended agents · reviewed {inventory.reviewed}"
    lines = [header, ""]
    grouped = _by_agent(inventory, findings)
    for agent in inventory.agents:
        agent_findings = grouped[agent.id]
        verdict = worst(agent_findings)
        status = "OK" if verdict in (None, Severity.INFO) else verdict.value.upper()
        lines.append(f"[{status:5}] {agent.id}  ({agent.access_pattern}, runs as {agent.runs_as})")
        lines.append(f"        policy target: {policy_target(agent)}")
        for f in sorted(agent_findings, key=lambda x: -x.severity.rank):
            lines.append(f"        {ICON[f.severity]} {f.rule}  {f.message}")
        lines.append("")
    s = summary(findings)
    lines.append(f"{s['block']} block · {s['warn']} warn · {s['info']} info")
    return "\n".join(lines)


def render_markdown(inventory: Inventory, findings: list[Finding]) -> str:
    out = [
        f"# Unattended agent audit · {inventory.company}",
        "",
        "| Agent | Access pattern | Runs as | Policy target | Verdict |",
        "| --- | --- | --- | --- | --- |",
    ]
    grouped = _by_agent(inventory, findings)
    for agent in inventory.agents:
        verdict = worst(grouped[agent.id])
        v = "ok" if verdict in (None, Severity.INFO) else verdict.value
        out.append(f"| `{agent.id}` | {agent.access_pattern} | {agent.runs_as} | {policy_target(agent)} | **{v}** |")
    out += ["", "## Findings", "", "| Agent | Rule | Severity | Message |", "| --- | --- | --- | --- |"]
    for f in sorted(findings, key=lambda x: (x.agent_id, -x.severity.rank, x.rule)):
        out.append(f"| `{f.agent_id}` | {f.rule} | {f.severity.value} | {f.message} |")
    return "\n".join(out) + "\n"


def render_json(inventory: Inventory, findings: list[Finding]) -> str:
    payload = {
        "company": inventory.company,
        "reviewed": inventory.reviewed,
        "summary": summary(findings),
        "agents": [
            {
                "id": a.id,
                "access_pattern": a.access_pattern,
                "runs_as": a.runs_as,
                "policy_target": policy_target(a),
                "findings": [
                    {"rule": f.rule, "severity": f.severity.value, "message": f.message}
                    for f in findings
                    if f.agent_id == a.id
                ],
            }
            for a in inventory.agents
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


RENDERERS = {"text": render_text, "markdown": render_markdown, "json": render_json}
