# Aplica o patch de exposicao controlada do Ultron RE no runtime do Ultron Next.
# Executar UMA vez como SYSTEM via ultron_admin_task. Faz backup e reinicio cooperativo.
$ErrorActionPreference = 'Stop'
$src = 'E:\IA LOCAL\GitHub\ultron-reverse-engineering\install\ultron-next'
$dst = 'C:\ProgramData\UltronCommander\app\ultron-next\src'
$backup = 'C:\ProgramData\UltronCommander\state\backups\w20-ultron-re-' + (Get-Date).ToString('yyyyMMddTHHmmssZ')
New-Item -ItemType Directory -Force -Path $backup | Out-Null
Copy-Item -LiteralPath (Join-Path $dst 'tools.mjs') -Destination (Join-Path $backup 'tools.mjs') -Force
Copy-Item -LiteralPath (Join-Path $src 'reverse-engineering.mjs') -Destination (Join-Path $dst 'reverse-engineering.mjs') -Force
Copy-Item -LiteralPath (Join-Path $src 'tools.patched.mjs') -Destination (Join-Path $dst 'tools.mjs') -Force
$result = [ordered]@{
  ok = $true
  applied_utc = (Get-Date).ToUniversalTime().ToString('o')
  backup = $backup
  tools_sha256 = (Get-FileHash -LiteralPath (Join-Path $dst 'tools.mjs') -Algorithm SHA256).Hash
  module_sha256 = (Get-FileHash -LiteralPath (Join-Path $dst 'reverse-engineering.mjs') -Algorithm SHA256).Hash
}
$receipt = 'E:\IA LOCAL\GitHub\ultron-reverse-engineering\receipts\W20-ultron-next-patch.json'
$result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receipt -Encoding UTF8
foreach ($port in @(8765, 8768)) {
  $conn = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($conn) { Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue }
}
Write-Output ($result | ConvertTo-Json -Compress -Depth 6)
