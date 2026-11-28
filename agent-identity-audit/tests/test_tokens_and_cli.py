import json
from pathlib import Path

import pytest

from agent_identity_audit.cli import main
from agent_identity_audit.tokens import decode_claims, read_claims, read_token, unsigned_token

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def test_delegated_token_is_evaluated_as_the_user():
    reading = read_claims(load("delegated_claims.json"))
    assert reading.kind == "delegated"
    assert reading.subject == "user ana.costa@frasohome.example"
    assert "the user" in reading.policy_target


def test_app_only_token_is_evaluated_as_the_agent():
    reading = read_claims(load("app_only_claims.json"))
    assert reading.kind == "app-only"
    assert reading.permissions == ("Gold.Sales.Read",)
    assert "agent" in reading.policy_target


def test_round_trip_through_a_jwt():
    claims = load("delegated_claims.json")
    token = unsigned_token(claims)
    assert decode_claims(token) == claims
    assert read_token(token).kind == "delegated"


def test_not_a_jwt():
    with pytest.raises(ValueError):
        decode_claims("not-a-token")


def test_check_exits_1_on_the_sample_inventory(capsys):
    assert main(["check", str(ROOT / "inventory" / "frasohome_agents.yaml")]) == 1
    out = capsys.readouterr().out
    assert "collections-reminders" in out
    assert "block" in out


def test_check_json_is_valid(capsys):
    main(["check", str(ROOT / "inventory" / "frasohome_agents.yaml"), "--format", "json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["summary"]["block"] > 0
    assert len(payload["agents"]) == 6


def test_clean_inventory_exits_0(tmp_path):
    clean = tmp_path / "clean.yaml"
    clean.write_text(
        "company: X\nagents:\n"
        "  - id: digest\n    access_pattern: autonomous\n    runs_as: agent:digest\n    identity: abc\n"
        "    owner: a@b\n    owner_status: active\n    logs_permission_used: true\n    spend_cap_eur: 5\n",
        encoding="utf-8",
    )
    assert main(["check", str(clean)]) == 0
    assert main(["check", str(clean), "--fail-on", "warn"]) == 0


def test_whoami_with_claims(capsys):
    assert main(["whoami", "--claims", str(ROOT / "examples" / "app_only_claims.json")]) == 0
    assert "app-only" in capsys.readouterr().out
