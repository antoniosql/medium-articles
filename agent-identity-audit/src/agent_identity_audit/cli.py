"""Command line: agent-audit check | targets | whoami."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .checks import Severity, audit, policy_target
from .model import InventoryError, load_inventory
from .report import RENDERERS
from .tokens import read_claims, read_token

DEFAULT_INVENTORY = Path("inventory/frasohome_agents.yaml")


def _cmd_check(args: argparse.Namespace) -> int:
    inventory = load_inventory(args.inventory)
    findings = audit(inventory)
    print(RENDERERS[args.format](inventory, findings))
    threshold = Severity(args.fail_on).rank
    failing = [f for f in findings if f.severity.rank >= threshold]
    return 1 if failing else 0


def _cmd_targets(args: argparse.Namespace) -> int:
    inventory = load_inventory(args.inventory)
    width = max(len(a.id) for a in inventory.agents)
    for agent in inventory.agents:
        print(f"{agent.id:<{width}}  {agent.access_pattern or '?':<15} -> {policy_target(agent)}")
    return 0


def _cmd_whoami(args: argparse.Namespace) -> int:
    if args.claims:
        reading = read_claims(json.loads(Path(args.claims).read_text(encoding="utf-8")))
    else:
        reading = read_token(args.token)
    print(f"token kind     : {reading.kind}")
    print(f"subject        : {reading.subject}")
    print(f"client         : {reading.client}")
    print(f"permissions    : {', '.join(reading.permissions) or '-'}")
    print(f"policy target  : {reading.policy_target}")
    if reading.note:
        print(f"note           : {reading.note}")
    print("(signature NOT verified: inspection only)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent-audit", description="Audit how unattended agents are identified.")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="run every rule against the inventory")
    check.add_argument("inventory", nargs="?", default=DEFAULT_INVENTORY, type=Path)
    check.add_argument("--format", choices=sorted(RENDERERS), default="text")
    check.add_argument("--fail-on", choices=["block", "warn"], default="block",
                       help="exit 1 when a finding of this severity or worse exists (default: block)")
    check.set_defaults(func=_cmd_check)

    targets = sub.add_parser("targets", help="who a Conditional Access policy has to target, per agent")
    targets.add_argument("inventory", nargs="?", default=DEFAULT_INVENTORY, type=Path)
    targets.set_defaults(func=_cmd_targets)

    whoami = sub.add_parser("whoami", help="read an access token (unverified) and say who is evaluated")
    source = whoami.add_mutually_exclusive_group(required=True)
    source.add_argument("--token", help="a JWT access token")
    source.add_argument("--claims", help="a JSON file with token claims")
    whoami.set_defaults(func=_cmd_whoami)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (InventoryError, ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
