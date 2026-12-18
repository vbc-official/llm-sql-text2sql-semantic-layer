---
name: llm-sql-text2sql-semantic-layer
description: >-
  Use when: Allowing business users or analysts to ask natural-language questions over relational databases or data warehouses. Builds accurate, injection-safe Text-to-SQL agents using curated semantic layer metadata, AST-parsed read-only SQL validation, row-level tenant enforcement, and bounded query execution. Produces: Curated semantic layer YAML/JSON with metrics, joins, and enum values. | Kích hoạt khi cần: Text-to-SQL Agent chỉ đọc an toàn với lớp bảo vệ Semantic Layer - Xây dựng Text-to-SQL agent chính xác và chống SQL injection nhờ metadata semantic layer chuẩn hóa, kiểm tra AST SQL chỉ đọc, phân quyền theo tenant và giới hạn tài nguyên truy vấn..
---

# Safe Read-Only Text-to-SQL Agents with Semantic Layer Guardrails (Text-to-SQL Agent chỉ đọc an toàn với lớp bảo vệ Semantic Layer)

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** AI, LLM & Agent Engineering | **Repository:** `vbc-official/llm-sql-text2sql-semantic-layer`
> **VI Summary:** Xây dựng Text-to-SQL agent chính xác và chống SQL injection nhờ metadata semantic layer chuẩn hóa, kiểm tra AST SQL chỉ đọc, phân quyền theo tenant và giới hạn tài nguyên truy vấn.

## 1. When to Use / Khi nào kích hoạt
- Allowing business users or analysts to ask natural-language questions over relational databases or data warehouses.
- Replacing brittle raw-DDL prompting that generates wrong joins, hallucinated columns, or unsafe mutations.
- Enforcing strict tenant isolation, PII column masking, and query cost limits on LLM-generated SQL.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- Never expose raw, undocumented 200-table schemas; provide a curated semantic layer with approved tables, join paths, metric definitions, and sample values.
- Enforce read-only safety deterministically via database role permissions AND SQL AST validation, never via prompt instructions alone.
- Validate and dry-run/EXPLAIN generated SQL before execution to catch syntax errors, disallowed tables, and runaway full-table scans.
- Always inject or verify tenant/row-level security predicates outside the LLM's control.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **Target Database & Dialect** | Postgres, Snowflake, BigQuery, SQLite, or DuckDB dialect and read-only connection string. |
| **Curated Semantic Layer** | Allowed tables, column descriptions, canonical metric formulas, and explicit foreign-key join graph. |
| **Security & Tenant Scope** | Restricted PII columns, mandatory `tenant_id` filter, and max row/timeout limits. |
| **Golden Question-SQL Set** | 25 to 100 verified business questions with expected SQL or result sets. |

## 4. Step-by-Step Workflow / Quy trình thực hiện
### Step 1: Build a Curated Semantic Layer
  - Document only approved analytics tables/views, business metric definitions (for example, `net_revenue = gross - refunds`), and valid join keys.
  - Include low-cardinality enum sample values (for example, `status IN ('paid', 'refunded', 'pending')`) so the model does not guess filter literals.

### Step 2: Retrieve Relevant Schema Subset Dynamically
  - For large warehouses, retrieve only the top 5 to 10 relevant table definitions and canonical few-shot SQL examples matching the user question.
  - Force the model to output SQL in a structured JSON object alongside its assumptions and selected tables.

### Step 3: Validate SQL via AST Parser and Policy Engine
  - Parse the generated SQL with a real SQL parser (such as `sqlglot`) and reject anything other than a single `SELECT` / `WITH ... SELECT` statement.
  - Verify every referenced table and column against the allowlist, block `SELECT *` on wide/PII tables, and enforce a `LIMIT` cap.

### Step 4: Enforce DB-Level Read-Only Role and Cost Guards
  - Execute queries using a dedicated read-only database user with `statement_timeout` (for example, 10s) and `max_bytes_billed` or `EXPLAIN` cost threshold.
  - Wrap or inject mandatory `tenant_id = :ctx_tenant_id` predicates programmatically via AST rewrite or DB Row-Level Security (RLS).

### Step 5: Self-Repair on DB Errors and Present Transparently
  - If execution fails with a syntax or column error, allow at most 1 to 2 bounded repair attempts with the exact DB error message.
  - Return the answer with the executed SQL query (or summary of filters/date ranges used) so users can verify the logic.

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- Defense-in-Depth Rule: Enforce read-only at 3 layers: (1) Prompt, (2) SQL AST allowlist (`SELECT` only, no DDL/DML/PRAGMA), and (3) DB read-only role + RLS.
- Result Row Cap: Automatically enforce `LIMIT <= 500` on exploratory queries to prevent memory or context overflow.
- Ambiguity Clarification: When a metric or timeframe ('recent', 'top customers') is underspecified, ask a 1-turn clarification or state the exact default used.

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Dumping 150 raw `CREATE TABLE` statements into the prompt without join hints or metric definitions.
- [!] Relying on regex like `if 'DROP' in sql` instead of a full SQL AST parser, which is easily bypassed by comments or CTEs.
- [!] Letting the LLM write `WHERE tenant_id = ...` itself instead of enforcing tenant isolation in DB RLS or AST rewriting.

### Verification Checklist
- [ ] Curated semantic layer YAML/JSON with metrics, joins, and enum values.
- [ ] SQL AST validator enforcing single-SELECT, table/column allowlists, and LIMIT.
- [ ] Read-only DB role configuration with statement timeout and tenant RLS.
- [ ] Golden Text-to-SQL eval suite measuring execution accuracy and policy blocks.
