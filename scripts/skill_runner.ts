import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
