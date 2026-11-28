# W02 — Validação da toolchain (sem instalação duplicada)

**Data:** 2026-11-28 | **Resultado:** PASS | **Receipt:** `receipts/W02-toolchain-validation.json`

## Decisão

A toolchain RE já instalada no host foi **validada e reaproveitada**. Nenhum motor foi reinstalado. O instalador deste repositório cobre apenas o **MCP Ultron RE** e seu registro, com rollback.

## Motores validados por sonda real (`reverse_health`)

| Motor | Licença | Status | Função |
|---|---|---|---|
| Ghidra 12.1.4 | Apache-2.0 | INSTALLED_VERSION_STDERR | descompilação nativa / headless |
| Rizin 0.9.1 | LGPL-3.0 | INSTALLED | funções, imports, exports, pseudocódigo |
| rz-bin 0.9.1 | LGPL-3.0 | INSTALLED | metadados JSON |
| JADX 0.7.1 | Apache-2.0 | INSTALLED | DEX/APK → Java |
| APKTool 3.0.3 | Apache-2.0 | INSTALLED | manifest/permissões |
| JDK 21.0.13 LTS | GPL+CPE | INSTALLED | runtime |
| WABT | Apache-2.0 | INSTALLED | WebAssembly |
| Wireshark tshark | GPL-2.0+ | INSTALLED | capturas registradas |
| MinGW gcc | GPL-3.0 | INSTALLED | artefatos de teste próprios |

`INSTALLED_VERSION_STDERR` para Ghidra significa: binário presente e executável, mas a sonda `-version` escreve a versão no stderr/usa fluxo interativo; não é falha de instalação.

## Instalador reproduzível

`install/install.ps1`:
1. verifica Python 3.12 + módulo `mcp` (já presentes);
2. cria diretórios `samples/`, `work/`, `reports/`, `audit/`;
3. registra o servidor `ultron-reverse-engineering` no `opencode.json` com backup;
4. grava receipt de instalação.

`install/rollback.ps1` restaura o `opencode.json` a partir do backup e remove apenas o registro deste MCP — nenhum motor é removido.

## Integridade e procedência

- JADX: JAR `jadx-headless-mcp-0.7.1-all.jar`, 42.619.858 bytes, open source Apache-2.0.
- APKTool: `apktool_3.0.3.jar`, open source Apache-2.0.
- Rizin: `rizin 0.9.1 @ windows-x86-64`, commit `c3a90e9226d977f58f4e9c75f78fa6b07afe13c7`.
- Ghidra: distribuição `ghidra_12.1.4_PUBLIC`, Apache-2.0.
- Nenhuma licença paga foi adquirida; IDA Pro permanece como avaliação documental (`ida-pro_95_x64win.exe` presente, sem instalação nesta missão).
