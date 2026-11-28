# Agent identity audit: whose token is your 3 a.m. agent using?

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/tests-23%20passing-brightgreen.svg)](tests/)

Companion code for the Medium article **[Your Agent Runs at 3 a.m. Whose Token Is It Using?](https://medium.com/@antoniosql/your-agent-runs-at-3-a-m-whose-token-is-it-using-91f3a7a9104d)**

> FraSoHome, a fictional home-furnishing retailer, has six agents that run without anyone watching.
> This repository writes them down as an inventory, checks each one against six rules, and tells you
> who a Conditional Access policy actually evaluates when the agent calls an API: the agent, or you.

Everything here runs offline. No tenant, no cloud subscription, nothing to deploy and nothing to tear down.

## What this repository demonstrates

```text
 inventory/frasohome_agents.yaml        agent-audit check        BLOCK / WARN / INFO per agent
 one record per unattended agent  ───►  six rules from the  ───► exit 1 on any BLOCK (CI gate)
 (identity, owner, permissions,          article + policy         Markdown report for the review
  actions, logging, spend cap)           target per pattern

 an access token (or its claims)  ───►  agent-audit whoami  ───► delegated or app-only, and who
                                                                  the policy engine evaluates
```

| Access pattern | Who a Conditional Access policy has to target |
| --- | --- |
| `on_behalf_of` | The signed-in **user**. Selecting the agent identity does not cover these requests |
| `autonomous` | The **agent identity** or its blueprint |
| `agent_user` | The agent's **user account** (Agents > agent users) |
| `inherited_user` | The **person** whose session it borrowed. The platform never sees an agent |
| `api_key` | **Nobody**. No token is issued, so Conditional Access cannot evaluate it |

The first three rows follow Microsoft Learn,
[Conditional Access for agents](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id)
(checked November 2026): a policy applies to the subject of the token.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"

python -m pytest -q                # 23 tests
agent-audit check                  # audits inventory/frasohome_agents.yaml, exits 1 on a BLOCK
agent-audit targets                # who each agent's policies apply to
agent-audit whoami --claims examples/delegated_claims.json
agent-audit whoami --claims examples/app_only_claims.json
```

```text
[BLOCK] collections-reminders  (inherited_user, runs as maria.lopez@frasohome.example)
        policy target: the person whose session or credentials it uses; the platform never sees an agent
        BLOCK ID-01  Runs with maria.lopez@frasohome.example's session: it can do everything that person can ...
        BLOCK ACT-01  send_reminder_email cannot be undone and runs without approval ...
        WARN  PERM-01  Permissions the job does not need: ['Customers.ReadWrite', 'Files.ReadWrite.All', 'Mail.Read'].
...
8 block · 9 warn · 1 info
```

## The rules

| Rule | Severity | What it checks |
| --- | --- | --- |
| `INV-01` | block | The record says how the agent authenticates (`access_pattern`) and as whom (`runs_as`) |
| `OWNER-01/02/03` | block / block / warn | A named owner exists, has not left the company, and is confirmed as active |
| `ID-01` | block | The agent does not run inside a person's session or with their stored credentials |
| `ID-02` | block | The agent does not authenticate with a static API key |
| `ID-03` | warn | Acting on behalf of a user comes with a written reason (permissions on the data must follow the user) |
| `ID-04` | warn | An agent identity is recorded when the pattern needs one |
| `ID-05` | warn | One agent is not governed by two identity models without a written rule for which one wins |
| `PERM-01` | warn | No permissions beyond what the job needs |
| `LOG-01` | warn | Each action is logged with the identity and the permission it used |
| `ACT-01` | block | Irreversible actions wait for a yes to that action, or carry a recorded waiver |
| `ACT-02` | info | Approval is not required for everything, which turns it into a reflex click |
| `COST-01` | warn | There is a spend cap |
| `FLAG-01` | block | "I am unattended" comes from configuration, never from content the agent reads |

## Use it on your own agents

1. Copy `inventory/frasohome_agents.yaml` and write one record per agent that runs on a schedule or on events.
   The header of the file explains each `access_pattern`.
2. Run `agent-audit check your_inventory.yaml`. Fix the BLOCKs or stop those agents. Decide each WARN in writing.
3. Keep the report: `scripts/audit.sh your_inventory.yaml` (or `scripts\audit.ps1`) writes a dated
   Markdown file to `reports/`.
4. Make it a gate: `ci/agent-audit.yml` is a GitHub Actions workflow that fails a pull request when an agent
   added to the inventory has a BLOCK finding.

To check a real token from a test tenant, pass it to `agent-audit whoami --token <jwt>`. Delegated tokens
carry `scp` and are evaluated as the user; app-only tokens carry `roles` and are evaluated as the calling identity.
The command decodes the payload **without verifying the signature**: it is for inspection, never for authorisation.

## Repository layout

```text
agent-identity-audit/
├── inventory/frasohome_agents.yaml   # six fictional agents, synthetic data
├── examples/                         # claims of a delegated and an app-only token
├── src/agent_identity_audit/
│   ├── model.py                      # inventory model and YAML loader
│   ├── checks.py                     # the rules and the policy-target table
│   ├── tokens.py                     # unverified JWT reading: delegated or app-only
│   ├── report.py                     # text, Markdown and JSON output
│   └── cli.py                        # agent-audit check | targets | whoami
├── tests/                            # pytest, 23 tests
├── scripts/audit.sh · audit.ps1      # dated Markdown report, exit 1 on BLOCK
└── ci/agent-audit.yml                # pull-request gate (GitHub Actions)
```

## Notes and limits

- The inventory is the control. The tool only reads what you write down; it does not discover agents. In
  Microsoft environments, Agent 365 can sync agents from connected platforms into a registry (preview in
  November 2026); use it as a source to fill the inventory, not as a substitute for the owner's decisions.
- `agent_user` tokens look like a user's delegated token. Telling an agent's user account from a person needs a
  directory lookup, which this offline tool does not do.
- Product status quoted here was checked in November 2026 and will change.

## License

MIT. See [LICENSE](LICENSE).
