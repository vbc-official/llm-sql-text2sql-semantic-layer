#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="191"
SKILL_SLUG="llm-sql-text2sql-semantic-layer"
REPO_URL="https://github.com/vbc-official/llm-sql-text2sql-semantic-layer.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Target Database & Dialect" "Postgres, Snowflake, BigQuery, SQLite, or DuckDB dialect and read-only connection string."
  printf '  - %s: %s\n' "Curated Semantic Layer" "Allowed tables, column descriptions, canonical metric formulas, and explicit foreign-key join graph."
  printf '  - %s: %s\n' "Security & Tenant Scope" "Restricted PII columns, mandatory `tenant_id` filter, and max row/timeout limits."
  printf '  - %s: %s\n' "Golden Question-SQL Set" "25 to 100 verified business questions with expected SQL or result sets."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Curated semantic layer YAML/JSON with metrics, joins, and enum values."
  printf '%s\n' "2. [ ] SQL AST validator enforcing single-SELECT, table/column allowlists, and LIMIT."
  printf '%s\n' "3. [ ] Read-only DB role configuration with statement timeout and tenant RLS."
  printf '%s\n' "4. [ ] Golden Text-to-SQL eval suite measuring execution accuracy and policy blocks."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
