# Instalador do Ultron Reverse Engineering MCP (nao reinstala motores RE).
$ErrorActionPreference = 'Stop'
$repo = if ($env:ULTRON_RE_REPO) { $env:ULTRON_RE_REPO } else { Split-Path -Parent $PSScriptRoot }
$python = if ($env:ULTRON_RE_PYTHON) { $env:ULTRON_RE_PYTHON } else { (Get-Command python -ErrorAction Stop).Source }

if (-not (Test-Path -LiteralPath $python)) { throw "PYTHON_MISSING: $python" }
& $python -c "import mcp" 2>$null
if ($LASTEXITCODE -ne 0) { throw 'MCP_SDK_MISSING: instale mcp>=1.0.0 no Python 3.12' }

foreach ($dir in @('samples','work','reports','audit','receipts','backups')) {
    New-Item -ItemType Directory -Force -Path (Join-Path $repo $dir) | Out-Null
}

& $python (Join-Path $repo 'install\register_mcp.py')
if ($LASTEXITCODE -ne 0) { throw 'REGISTRATION_FAILED' }

& $python (Join-Path $repo 'tests\mcp_transport_smoke.py')
if ($LASTEXITCODE -ne 0) { throw 'MCP_SMOKE_FAILED' }

Write-Host 'INSTALL_OK ultron-reverse-engineering'
