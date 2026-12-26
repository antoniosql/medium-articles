# metric-decision-records

Companion code for the Medium article **"Active Customer" Is a Decision. Put It in Git.**

A metric decision record (`decisions/0001-active-customer.yaml`) keeps the approved definition of a business term, its owner, its review date and the definitions that were rejected, as runnable SQL. The checker finds dashboards, notebooks and agent queries that use the term with any other definition, and says which one they used.

Everything is synthetic. FraSoHome is a fictional retailer. It runs offline on DuckDB: no warehouse and no model calls.

```bash
pip install -r requirements.txt
python -m pytest -q
python -m mdr --today 2026-12-26    # exits with 1: the sample has three violations on purpose
```

| Rule | Level | Fires when |
| --- | --- | --- |
| REC-01 | BLOCK | The record has no named person as owner |
| REC-02 | BLOCK / WARN | Dates are missing / the review date has passed |
| REC-03 | BLOCK | A definition was rejected without a reason |
| REC-04 | BLOCK | The probe data cannot tell two definitions apart |
| REC-05 | BLOCK | The live metric no longer computes what was decided |
| USE-01 | WARN | A consumer recomputes the approved definition instead of reading the metric |
| USE-02 | BLOCK | A consumer uses a rejected definition |
| USE-03 | BLOCK | A consumer uses a definition nobody decided |

## Adapting it

- `mdr/probe.py`: `ATTRIBUTES` and `CELLS` list what your definitions can depend on. Add a value for every boundary that matters.
- `consumers/`: replace the samples with an export of your dashboard SQL and your agent's query log.
- Consumer SQL is read as DuckDB SQL. For another engine, set the source dialect in the `sqlglot` calls and check the conversion.

## CI

`ci/` holds two examples to copy into your own repository: `metric-decisions.yml` goes in `.github/workflows/`, and `CODEOWNERS.example` becomes `.github/CODEOWNERS`. They are inactive here, because the sample is meant to fail the check.

## Limits

- A consumer is found by its title, question or column alias. If none contains the term, it is not checked.
- A consumer that reads the approved metric passes, even if it then adds its own filter.
- The figure is taken from the last column and added up over the groups, so a trend by month cannot be decoded.
- The probe only separates definitions along the attributes in `CELLS`: 12 and 11 months give the same result here.
