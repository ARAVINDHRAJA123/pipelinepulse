# AGENTS.md — PipelinePulse

Unified read-only data-pipeline triage CLI across dbt `run_results.json`, BigQuery failed jobs, and Airflow task logs with graceful degradation.

## Non-Negotiable Rules
1. **Strictly read-only.** Reads local logs/JSON and BigQuery `INFORMATION_SCHEMA` metadata only; never modifies pipelines or tables.
2. **Graceful degradation.** Missing sources are skipped or reported cleanly without crashing the triage run.

## Entry Points
- **CLI (Markdown or JSON):** `pulse --dbt-results target/run_results.json --skip-bigquery --format json`.
- **CI Failure Gate:** `pulse --dbt-results target/run_results.json --skip-bigquery --fail-on-issues` (exits `1` if issues are found, `2` if a source could not be read or checked).
- **Skill Playbook:** `.github/skills/pipelinepulse/SKILL.md`, mirrored to `.claude/skills/` (Claude Code) and `.agents/skills/` (Codex). Keep the three copies identical.

## Verification
```bash
pytest -q
```
