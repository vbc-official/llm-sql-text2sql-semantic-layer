<#
.SYNOPSIS
PowerShell runner for standalone skill repository llm-sql-text2sql-semantic-layer.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/llm-sql-text2sql-semantic-layer'
)

$ErrorActionPreference = 'Stop'
$SkillId = '191'
$SkillSlug = 'llm-sql-text2sql-semantic-layer'
$RepoUrl = 'https://github.com/vbc-official/llm-sql-text2sql-semantic-layer.git'

$RequiredInputs = @(
    @{ Field = 'Target Database & Dialect'; Detail = 'Postgres, Snowflake, BigQuery, SQLite, or DuckDB dialect and read-only connection string.' },
    @{ Field = 'Curated Semantic Layer'; Detail = 'Allowed tables, column descriptions, canonical metric formulas, and explicit foreign-key join graph.' },
    @{ Field = 'Security & Tenant Scope'; Detail = 'Restricted PII columns, mandatory `tenant_id` filter, and max row/timeout limits.' },
    @{ Field = 'Golden Question-SQL Set'; Detail = '25 to 100 verified business questions with expected SQL or result sets.' }
)
$Checklist = @(
    'Curated semantic layer YAML/JSON with metrics, joins, and enum values.',
    'SQL AST validator enforcing single-SELECT, table/column allowlists, and LIMIT.',
    'Read-only DB role configuration with statement timeout and tenant RLS.',
    'Golden Text-to-SQL eval suite measuring execution accuracy and policy blocks.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Safe Read-Only Text-to-SQL Agents with Semantic Layer Guardrails'
            Category = 'AI, LLM & Agent Engineering'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
