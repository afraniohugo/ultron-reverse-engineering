# Rollback: remove apenas o registro do Ultron RE MCP do opencode.json.
# Nao remove ferramentas, nao altera servicos locais.
$ErrorActionPreference = 'Stop'
$config = if ($env:OPENCODE_CONFIG) { $env:OPENCODE_CONFIG } else { Join-Path $env:USERPROFILE '.config\opencode\opencode.json' }
$repo = if ($env:ULTRON_RE_REPO) { $env:ULTRON_RE_REPO } else { Split-Path -Parent $PSScriptRoot }
$backups = Join-Path $repo 'backups'
$key = 'ultron-reverse-engineering'

if (-not (Test-Path -LiteralPath $config)) { throw "CONFIG_MISSING: $config" }
$backup = Get-ChildItem -LiteralPath $backups -Filter 'opencode.json.bak_*' -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $backup) { throw 'NO_BACKUP_FOUND' }
Copy-Item -LiteralPath $backup.FullName -Destination $config -Force
Write-Host "ROLLBACK_OK restored=$($backup.FullName) removed=$key"
