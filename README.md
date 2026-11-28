# Ultron Reverse Engineering MCP

MCP modular de engenharia reversa para o ecossistema AFRANTECH. Expõe 15 ferramentas `reverse_*` sobre a toolchain **já instalada** no OptimusPrime (Ghidra, Rizin, JADX, APKTool, WABT, Wireshark, MinGW), sem reinstalar motores e sem executar binários desconhecidos.

## Segurança (padrão)

- **Somente leitura** no alvo; motores recebem o arquivo como dado.
- **Allowlist** de diretórios (`policy.json`); `resolve(strict=True)` bloqueia escape por junction/symlink.
- **Redação** automática de credenciais em qualquer resposta/relatório.
- **Auditoria** JSONL com corrente SHA-256 e lock interprocessos.
- **Resiliência**: circuit breaker por motor, backoff exponencial, limite de concorrência, timeout e isolamento de stdin (`DEVNULL`).
- Adaptadores independentes: PE/ELF nativo, Rizin/rz-bin, JADX, APKTool, WABT, YARA opcional e ponte REA/Ghidra opcional.

## Instalação

```powershell
.\install\install.ps1
```

Rollback (remove apenas o registro do MCP):

```powershell
.\install\rollback.ps1
```

## Uso via MCP

```json
{ "tool": "reverse_analyze_dll", "path": "E:\\...\\samples\\hello_v1.exe" }
```

Ferramentas: `reverse_health`, `reverse_detect_binary`, `reverse_analyze_executable`, `reverse_analyze_dll`, `reverse_analyze_apk`, `reverse_extract_strings`, `reverse_list_imports`, `reverse_list_exports`, `reverse_list_permissions`, `reverse_list_functions`, `reverse_decompile_function`, `reverse_dependency_analysis`, `reverse_compare_versions`, `reverse_yara_scan`, `reverse_generate_report`.

## Testes

```powershell
$env:PYTHONPATH = "src"
python -m pytest tests -q
```

CI roda testes portáteis sem exigir os motores locais.

## Limitativas declaradas

- YARA nativo, Detect It Easy, Cutter GUI, `ilspycmd` e licença IDA Pro não estavam disponíveis; o MCP reporta `UNAVAILABLE` em vez de inventar resultados.
- `reverse_decompile_function` em binário nativo usa `pdc` do Rizin (pseudocódigo); descompilação C completa depende da ponte REA/Ghidra (`engine: "ghidra"`).
- Nenhuma análise estática prova comportamento em tempo de execução.
