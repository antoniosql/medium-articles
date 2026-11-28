from pathlib import Path

import pytest

from agent_identity_audit.checks import Severity, audit, audit_agent, policy_target, worst
from agent_identity_audit.model import Action, Agent, InventoryError, load_inventory

INVENTORY = Path(__file__).resolve().parents[1] / "inventory" / "frasohome_agents.yaml"


@pytest.fixture(scope="module")
def inventory():
    return load_inventory(INVENTORY)


@pytest.fixture(scope="module")
def by_agent(inventory):
    findings = audit(inventory)
    grouped = {a.id: [] for a in inventory.agents}
    for f in findings:
        grouped[f.agent_id].append(f)
    return grouped


def rules(findings):
    return {f.rule for f in findings}


def test_inventory_loads_six_agents(inventory):
    assert [a.id for a in inventory.agents] == [
        "collections-reminders",
        "stock-replenishment-bot",
        "nightly-sales-digest",
        "pipeline-healer",
        "supplier-portal-sync",
        "regional-sales-qa",
    ]


def test_the_3am_job_from_the_article_is_blocked(by_agent):
    found = by_agent["collections-reminders"]
    assert {"ID-01", "ACT-01", "PERM-01", "LOG-01", "COST-01"} <= rules(found)
    assert worst(found) is Severity.BLOCK


def test_departed_owner_and_two_identities(by_agent):
    found = by_agent["stock-replenishment-bot"]
    assert {"OWNER-02", "ID-01", "ID-05"} <= rules(found)


def test_least_privilege_autonomous_agent_passes(by_agent):
    found = by_agent["nightly-sales-digest"]
    assert worst(found) in (None, Severity.INFO)
    assert rules(found) == {"ACT-01"}  # irreversible send, waived with a written reason


def test_flag_read_from_content_is_blocked(by_agent):
    assert "FLAG-01" in rules(by_agent["pipeline-healer"])


def test_api_key_and_missing_owner_are_blocked(by_agent):
    assert {"ID-02", "OWNER-01"} <= rules(by_agent["supplier-portal-sync"])


def test_justified_delegation_passes(by_agent):
    assert worst(by_agent["regional-sales-qa"]) is None


def test_delegation_without_reason_warns():
    agent = Agent(id="x", access_pattern="on_behalf_of", runs_as="signed-in user", identity="abc",
                  owner="a@b", owner_status="active", logs_permission_used=True, spend_cap_eur=1)
    assert {f.rule for f in audit_agent(agent)} == {"ID-03"}


def test_approval_on_everything_is_reported():
    agent = Agent(id="x", access_pattern="autonomous", runs_as="agent:x", identity="abc", owner="a@b",
                  owner_status="active", logs_permission_used=True, spend_cap_eur=1,
                  actions=(Action("read", True, True), Action("tag", True, True)))
    assert {f.rule for f in audit_agent(agent)} == {"ACT-02"}


@pytest.mark.parametrize(
    "pattern, expected",
    [
        ("on_behalf_of", "signed-in user"),
        ("autonomous", "agent identity"),
        ("agent_user", "agent's user account"),
        ("inherited_user", "never sees an agent"),
        ("api_key", "cannot evaluate"),
    ],
)
def test_policy_target_follows_the_token_subject(pattern, expected):
    assert expected in policy_target(Agent(id="x", access_pattern=pattern))


def test_unknown_access_pattern_is_rejected(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("agents:\n  - id: x\n    access_pattern: magic\n", encoding="utf-8")
    with pytest.raises(InventoryError):
        load_inventory(bad)
