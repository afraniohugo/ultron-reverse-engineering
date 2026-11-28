# Rollback: remove apenas o registro do Ultron RE MCP do opencode.json.
# Nao remove ferramentas, nao altera servicos AFRANTECH.
$ErrorActionPreference = 'Stop'
$config = 'C:\Users\Afranio\.config\opencode\opencode.json'
$repo = 'E:\IA LOCAL\GitHub\ultron-reverse-engineering'
$backups = Join-Path $repo 'backups'
$key = 'ultron-reverse-engineering'

if (-not (Test-Path -LiteralPath $config)) { throw "CONFIG_MISSING: $config" }
$backup = Get-ChildItem -LiteralPath $backups -Filter 'opencode.json.bak_*' -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $backup) { throw 'NO_BACKUP_FOUND' }
Copy-Item -LiteralPath $backup.FullName -Destination $config -Force
Write-Host "ROLLBACK_OK restored=$($backup.FullName) removed=$key"
