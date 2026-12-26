# Medium Articles

Companion repositories for my Medium articles, consolidated into a single monorepo.
Each folder is a self-contained project with its own README, dependencies, and tests.

## Projects

| Folder | What it is |
| --- | --- |
| [databricks-dq-as-code](databricks-dq-as-code/) | Starter skeleton for **Data Quality as Code** on Databricks: Lakeflow Declarative Pipelines, Unity Catalog governance, reusable quality rules in a governed Delta table, and event-log observability. |
| [databricks-quality-delivery-demo](databricks-quality-delivery-demo/) | Runnable demo of **Data Quality Delivery**: define rules, apply them to a dataset, capture metrics, compare against a deployment gate, and promote only when the result is acceptable. Local `pandas` demo plus a Databricks Asset Bundle implementation. |
| [analytics-engineer-agent-manager](analytics-engineer-agent-manager/) | Companion to *[The Analytics Engineer Is Becoming an Agent Manager](https://medium.com/@antoniosql/the-analytics-engineer-is-becoming-an-ai-agent-manager-6be3c1614899?sk=9231139e94456c8e981bc343c78bb6fd)*. A dbt + DuckDB project showing the control system a team needs around a coding agent: intent, context bundles, decision rights, quality gates, and evidence. |
| [microsoft-decision-1-foundry](microsoft-decision-1-foundry/) | Companion to *Your agents don't need to think so much: Microsoft-Decision-1 in Foundry*. Bicep and scripts to deploy **Microsoft-Decision-1** in Microsoft Foundry, every request from the article, and two patterns ported from Jev on FraSoHome data: support-ticket triage and a brand-compliance gate for GenAI emails. |
| [ai-agent-unit-economics-calculator](ai-agent-unit-economics-calculator/) | Companion to *Your AI Agent Is Not Expensive Because of Tokens*. An Excel model for evaluating AI agents by **cost per successful outcome** rather than token spend alone. |
| [ossie-databricks-metric-views](ossie-databricks-metric-views/) | Companion to *[Apache Ossie Meets Databricks Metric Views: What Survives the Trip](https://medium.com/@antoniosql/apache-ossie-meets-databricks-metric-views-what-survives-the-trip-1def936e9aa7)*. FraSoHome sales semantics written once in **Apache Ossie**, sent to **Unity Catalog metric views** through the reference converter and as a native metric view, with Ossie relationships as metric view relationships (Beta) and a check that `MEASURE(net_sales)` matches plain SQL. |
| [agent-identity-audit](agent-identity-audit/) | Companion to *[Your Agent Runs at 3 a.m. Whose Token Is It Using?](https://medium.com/@antoniosql/your-agent-runs-at-3-a-m-whose-token-is-it-using-91f3a7a9104d)* An offline Python tool that audits **unattended AI agents** from a YAML inventory: whose identity each one runs with, who a Conditional Access policy actually evaluates (agent or user), named owners, excess permissions, approvals for irreversible actions, and a CI gate. FraSoHome sample inventory with six agents. |
| [metric-decision-records](metric-decision-records/) | Companion to *"Active Customer" Is a Decision. Put It in Git.* A **metric decision record** in YAML (approved definition, owner, review date and the definitions that were rejected, as runnable SQL) and an offline Python + DuckDB checker that tells you which definition each dashboard, notebook or agent query is really using. FraSoHome sample with three violations on purpose. |

## Working with a project

Each project keeps its own setup instructions. Start from its README:

```bash
cd <project-folder>
cat README.md
```


