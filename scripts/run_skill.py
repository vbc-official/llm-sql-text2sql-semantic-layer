#!/usr/bin/env python3
"""Python runner and input validator for llm-sql-text2sql-semantic-layer."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "191",
  "slug": "llm-sql-text2sql-semantic-layer",
  "title": "Safe Read-Only Text-to-SQL Agents with Semantic Layer Guardrails",
  "description": "Builds accurate, injection-safe Text-to-SQL agents using curated semantic layer metadata, AST-parsed read-only SQL validation, row-level tenant enforcement, and bounded query execution.",
  "category": "AI, LLM & Agent Engineering",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Target Database & Dialect",
      "detail": "Postgres, Snowflake, BigQuery, SQLite, or DuckDB dialect and read-only connection string."
    },
    {
      "field": "Curated Semantic Layer",
      "detail": "Allowed tables, column descriptions, canonical metric formulas, and explicit foreign-key join graph."
    },
    {
      "field": "Security & Tenant Scope",
      "detail": "Restricted PII columns, mandatory `tenant_id` filter, and max row/timeout limits."
    },
    {
      "field": "Golden Question-SQL Set",
      "detail": "25 to 100 verified business questions with expected SQL or result sets."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Build a Curated Semantic Layer",
      "actions": [
        "Document only approved analytics tables/views, business metric definitions (for example, `net_revenue = gross - refunds`), and valid join keys.",
        "Include low-cardinality enum sample values (for example, `status IN ('paid', 'refunded', 'pending')`) so the model does not guess filter literals."
      ]
    },
    {
      "stepTitle": "Retrieve Relevant Schema Subset Dynamically",
      "actions": [
        "For large warehouses, retrieve only the top 5 to 10 relevant table definitions and canonical few-shot SQL examples matching the user question.",
        "Force the model to output SQL in a structured JSON object alongside its assumptions and selected tables."
      ]
    },
    {
      "stepTitle": "Validate SQL via AST Parser and Policy Engine",
      "actions": [
        "Parse the generated SQL with a real SQL parser (such as `sqlglot`) and reject anything other than a single `SELECT` / `WITH ... SELECT` statement.",
        "Verify every referenced table and column against the allowlist, block `SELECT *` on wide/PII tables, and enforce a `LIMIT` cap."
      ]
    },
    {
      "stepTitle": "Enforce DB-Level Read-Only Role and Cost Guards",
      "actions": [
        "Execute queries using a dedicated read-only database user with `statement_timeout` (for example, 10s) and `max_bytes_billed` or `EXPLAIN` cost threshold.",
        "Wrap or inject mandatory `tenant_id = :ctx_tenant_id` predicates programmatically via AST rewrite or DB Row-Level Security (RLS)."
      ]
    },
    {
      "stepTitle": "Self-Repair on DB Errors and Present Transparently",
      "actions": [
        "If execution fails with a syntax or column error, allow at most 1 to 2 bounded repair attempts with the exact DB error message.",
        "Return the answer with the executed SQL query (or summary of filters/date ranges used) so users can verify the logic."
      ]
    }
  ],
  "rules": [
    "Defense-in-Depth Rule: Enforce read-only at 3 layers: (1) Prompt, (2) SQL AST allowlist (`SELECT` only, no DDL/DML/PRAGMA), and (3) DB read-only role + RLS.",
    "Result Row Cap: Automatically enforce `LIMIT <= 500` on exploratory queries to prevent memory or context overflow.",
    "Ambiguity Clarification: When a metric or timeframe ('recent', 'top customers') is underspecified, ask a 1-turn clarification or state the exact default used."
  ],
  "pitfalls": [
    "Dumping 150 raw `CREATE TABLE` statements into the prompt without join hints or metric definitions.",
    "Relying on regex like `if 'DROP' in sql` instead of a full SQL AST parser, which is easily bypassed by comments or CTEs.",
    "Letting the LLM write `WHERE tenant_id = ...` itself instead of enforcing tenant isolation in DB RLS or AST rewriting."
  ],
  "checklist": [
    "Curated semantic layer YAML/JSON with metrics, joins, and enum values.",
    "SQL AST validator enforcing single-SELECT, table/column allowlists, and LIMIT.",
    "Read-only DB role configuration with statement timeout and tenant RLS.",
    "Golden Text-to-SQL eval suite measuring execution accuracy and policy blocks."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def export_markdown_report(payload: Dict[str, Any], out_path: Path) -> None:
    """Write a complete Markdown audit and checklist report to disk."""
    validation = validate_payload(payload)
    sections = [
        render_runbook(payload),
        "",
        "## Readiness Assessment",
        f"- Ready: {validation['ready']}",
        f"- Readiness Score: {validation['readinessPercent']}%",
        f"- Missing Fields: {', '.join(validation['missingFields']) or 'None'}",
        "",
        "## Key Rules & Guardrails",
    ]
    for rule in SKILL_SPEC["rules"]:
        sections.append(f"- {rule}")
    sections.append("")
    sections.append("## Common Pitfalls")
    for pitfall in SKILL_SPEC["pitfalls"]:
        sections.append(f"- {pitfall}")
    out_path.write_text("\n".join(sections) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
