# W01 — Inventário Ultron Reverse Engineering

**Data:** 2026-11-28 | **Host:** OptimusPrime | **Executor:** OpenCode | **Modo:** somente leitura

## 1. Memória recuperada

| Fonte | Resultado |
|---|---|
| `E:\IA LOCAL\notas\hermes-sessao\state\APRENDIZADOS.md` | 254 linhas lidas. Regra: escrita apenas por Hermes com receipt. Estado P0/P1 27/11 homologado; GameGuard preservado; GPU Arc B580 em HOLD. |
| `E:\IA LOCAL\HANDOFF.md` | Estado atual lido; `provider.no-route` pendente no OpenCode `:18896`; demais portas estáveis. |
| `E:\IA LOCAL\skills-compartilhadas\afrantech-mission-continuity\EXPERIENCIA-COLETIVA.md` | Protocolo: SurrealDB é registro comum; não criar novos daemons/kanban; não promover hipótese a fato. |
| Skill `reverse-engineer-anything` (REA) | Carregada. REA MCP já registrado e **com ferramentas ativas nesta sessão**. |

## 2. Ferramentas JÁ INSTALADAS (evitar duplicação)

Toolchain principal: `D:\IA_Local\ReverseEngineering\Tools\`

| Ferramenta | Versão/prova | Caminho | Estado |
|---|---|---|---|
| Ghidra | `ghidra_12.1.4_PUBLIC` | `D:\IA_Local\ReverseEngineering\Tools\Ghidra\...` e `E:\IA LOCAL\tools\ghidra` | Instalado, headless disponível |
| JADX headless MCP | `jadx-headless-mcp-0.7.1-all.jar` (42.6 MB) | `E:\IA LOCAL\tools\jadx-headless-mcp\...` | Instalado |
| APKTool | `3.0.3` | `E:\IA LOCAL\tools\apktool\apktool_3.0.3.jar` | Instalado |
| Rizin / rz-bin | `rizin 0.9.1 @ windows-x86-64`, commit `c3a90e9226d...` | `D:\IA_Local\ReverseEngineering\Tools\rizin\bin` | Instalado |
| JDK | `openjdk 21.0.13 LTS` | `E:\IA LOCAL\tools\jdk21` | Instalado |
| WABT | `wasm-objdump`, `wasm2wat`, `wasm-validate`, etc. | `D:\IA_Local\ReverseEngineering\Tools\wabt\bin` | Instalado |
| Wireshark | `tshark.exe`, `capinfos.exe` | `D:\IA_Local\ReverseEngineering\Tools\wireshark` | Instalado |
| Android platform-tools | adb configurado no REA (`REA_ADB_PATH`) | `D:\IA_Local\ReverseEngineering\Tools\Android\platform-tools` | Instalado |
| Android SDK | `build-tools`, `platforms`, `cmdline-tools` | `E:\AndroidSdk` | Instalado |
| ILSpy | GUI `.dll` assemblies presentes | `D:\IA_Local\ReverseEngineering\Tools\ilspy` | Instalado (sem `ilspycmd` CLI) |
| MinGW | `gcc.exe`, `objdump.exe`, `gdb.exe` | `D:\IA_Local\ReverseEngineering\Tools\mingw\bin` | Instalado |
| Sysinternals, x64dbg, nmap, 7zip | presentes | `D:\IA_Local\ReverseEngineering\Tools\...` | Instalados |
| IDA Pro | instaladores `ida-pro_95_x64win.exe` (9.5.1) + venv `ida-hcli` | `E:\IA LOCAL\ida95b1`, `E:\IA LOCAL\tools\ida-hcli` | Instaladores/venv presentes; não instalado nesta missão |
| Python | 3.12 | `C:\Users\Afranio\AppData\Local\Programs\Python\Python312` | Instalado |
| Módulos Python | `mcp` (SDK oficial), `frida`, `yaml` | Python 3.12 | Disponíveis |
| SurrealDB | `4.0.0` + `checkpoint_queue.py` | `E:\IA LOCAL\tools\surrealdb`, `E:\IA LOCAL\services\surrealdb` | Instalado |

**Não localizados:** YARA (`yara-python` ausente), Detect It Easy, Cutter GUI, `ilspycmd`, Frida CLI global (módulo Python `frida` existe).

## 3. Integrações MCP reutilizáveis

- **`rea` MCP ativo** — em `C:\Users\Afranio\.config\opencode\opencode.json`, com `GHIDRA_INSTALL_DIR`, `JAVA_HOME`, `REA_ANALYSIS_PROVIDER=ghidra`, `REA_JADX_MCP_JAR`, `REA_RIZIN_COMMAND`, `REA_WABT_BIN_DIRECTORY`, ADB/apktool/tshark/gdb/objdump.
- Ferramentas REA confirmadas vivas nesta sessão: `binary_session`, `open_binary`, `binary_overview`, `list_procedures`, `analyze_function`, `inspect_pe_imports`, `inspect_native_exports`, `inspect_android_package`, `inspect_apk_signature`, `execute_rizin_command`, `inspect_analysis_settings`, `inspect_adb_client`, `inspect_pcap_client`, `get_evidence_bundle`, `inspect_analysis_view`, entre outras.
- **`ultron-studio` MCP** — padrão de referência: JSON-RPC 2.0 stdio, sem dependências extras (`src/mcp.mjs`).
- **`context7-mcp`**, **`afrantech-ai-router` MCP**, **`ultron-android` MCP** — disponíveis.
- IDA Pro MCP (`mrexodia/ida-pro-mcp`): apenas avaliação documental; sem licença Pro ativa confirmada, sem aquisição paga.

## 4. Conclusão W01

A toolchain de engenharia reversa **já está homologada no host**. O valor acrescentado desta missão não é reinstalar motores, mas:

1. Criar o **Ultron Reverse Engineering MCP** — fachada modular com as 15 ferramentas `reverse_*` do objetivo, política de somente leitura, trilha de auditoria à prova de adulteração, circuit breaker/backoff/concorrência e adaptadores independentes por motor.
2. Integrar ao ecossistema (OpenCode, Hermes/Ultron Next, AI Router, SurrealDB, GitHub Projects #6).
3. Homologar com artefatos próprios: APK `FalaZe_Monitor_TAG03_v1.0.apk`, binários compilados com MinGW e JAR open source.

**Evidência:** todas as linhas acima foram obtidas por leitura direta de arquivos e execução de comandos locais nesta sessão; nenhuma ferramenta foi instalada nesta etapa.
