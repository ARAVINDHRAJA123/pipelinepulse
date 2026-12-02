# 🩺 PipelinePulse

**One triage report across dbt, BigQuery, and Airflow — instead of checking three dashboards.**

[![CI](https://img.shields.io/github/actions/workflow/status/ARAVINDHRAJA123/pipelinepulse/ci.yml?style=for-the-badge&logo=githubactions&logoColor=white&label=CI)](https://github.com/ARAVINDHRAJA123/pipelinepulse/actions)
[![Degrades gracefully](https://img.shields.io/badge/Design-Graceful_degradation-10b981?style=for-the-badge&logo=python&logoColor=white)](#design)

```
$ pulse --dbt-results dbt_project/target/run_results.json

# PipelinePulse — triage report

2 issue(s) across 1 source(s): 0 high, 2 medium, 0 low.

## MEDIUM
- [dbt] dbt test fail: not_null_orders_id — Got 1 result, configured to fail if != 0
- [dbt] dbt test fail: unique_customer_id — Got 3 results, configured to fail if != 0
```

## The idea

A modern data stack fails in three different places — a dbt test, a BigQuery job, an
Airflow task — and you check three different tools to find out which. PipelinePulse pulls
signal from all three into one ranked report: what broke, where, and how bad.

This is the scoped-down v1 of a bigger idea (a real-time cross-stack health platform);
this version is a CLI you point at your existing artifacts, not a hosted service — proving
the concept before building the platform around it.

## Sources (each optional — missing one doesn't break the others)

| Source | How | Requires |
|---|---|---|
| **dbt** | Parses `target/run_results.json`, the artifact dbt already writes after every run | Nothing — just the file |
| **BigQuery** | Recent failed jobs from `INFORMATION_SCHEMA.JOBS_BY_PROJECT` | GCP credentials (ADC) |
| **Airflow** | Scans a local task-log directory for failure markers | A logs/ directory |

## Design

Each source function returns `[]` on missing input rather than raising — a real pipeline
rarely has every signal available at once (you might not run Airflow locally, or have no
BigQuery access from this machine), and the tool should still report what it *could* check
instead of crashing on what it couldn't.

## Install & use

```bash
git clone https://github.com/ARAVINDHRAJA123/pipelinepulse.git
cd pipelinepulse
python3 -m venv venv && ./venv/bin/pip install -e .
export GCP_PROJECT=your-project   # optional, for the BigQuery check
./venv/bin/pulse --dbt-results path/to/target/run_results.json --airflow-logs path/to/logs/
```

## Stack

`Python` · `google-cloud-bigquery` (optional) · reads dbt's own JSON artifacts, no new instrumentation needed

---

Built by [Aravindhraja R](https://github.com/ARAVINDHRAJA123) · pairs with
[Data Quality Agent](https://github.com/ARAVINDHRAJA123/data-quality-agent) (deep root-cause
investigation once PipelinePulse tells you *which* dbt test to look at) and
[BigQuery Cost Sentinel](https://github.com/ARAVINDHRAJA123/bq-cost-sentinel).

---

## CI / JSON Mode & Agent Skill

```bash
pulse --dbt-results target/run_results.json --skip-bigquery --format json
pulse --dbt-results target/run_results.json --skip-bigquery --fail-on-issues
```

Exit codes: `0` OK, `1` issues found (with `--fail-on-issues`), `2` a source could not be read or checked (missing or malformed path, BigQuery unreachable).

Includes `AGENTS.md` and `.github/skills/pipelinepulse/SKILL.md` (mirrored to `.claude/skills/` and `.agents/skills/` so Claude Code and Codex load it too).

## License

[MIT](LICENSE)
