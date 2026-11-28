# W07 — Homologação operacional

**Data:** 2026-11-28 | **Resultado:** PASS (com limitações declaradas)

## Evidências

| Requisito | Evidência |
|---|---|
| Comunicação MCP real | `tests/mcp_transport_smoke.py`: `initialize` → protocolo `2025-11-25`, `list_tools` = 15, `call_tool` health=true e detecção PE. Harness carregou as 15 ferramentas em tempo real. |
| Análise estática funcional | `reverse_analyze_dll` no próprio `hello_v1.exe`: 46 imports; parser PE nativo + fallback rz-bin. |
| Descompilação | JADX no APK próprio `FalaZe_Monitor_TAG03_v1.0.apk`; Rizin `pdc` em nativo (declarado como pseudocódigo). |
| Extração de metadados | PE32+, machine `0x8664`, subsystem, DLL characteristics, 82 funções via Rizin. |
| Comparação entre versões | `reverse_compare_versions(hello_v1.exe, hello_v2.exe)` com `diff` estrutural. |
| Delegação agente → motor | `open_code → ultron-reverse-engineering → Rizin/parser nativo/JADX → envelope com audit_id` **e** `Hermes → mcp__ultron_reverse_engineering__reverse_* → motor → JSON + auditoria` (W09, tarefa Kanban `t_d1a80857` concluída com 3 ferramentas). |
| Tratamento de falhas | Falha `rz-bin` por stdin herdado do pipe MCP diagnosticada; corrigida com `stdin=DEVNULL` + retry/backoff. Parser PE nativo eliminou dependência nas operações críticas. |
| Recuperação automática | Circuit breaker CLOSED→OPEN→HALF_OPEN→CLOSED testado; backoff com 2 tentativas. |
| Auditoria íntegra | Bug de escrita concorrente entre processos encontrado e corrigido com lock interprocessos; teste com 4 processos × 12 entradas = 48 entradas, corrente íntegra. Log corrompido anterior arquivado em `audit/reverse-audit.broken-*.jsonl`. |
| Ausência de processos duplicados | Nenhum daemon novo criado; MCP registrado como servidor stdio sob demanda. Nenhum motor deixado em execução após timeout (`subprocess.run` com kill). |
| Controle CPU/RAM | `max_concurrency=2`, timeout por chamada, limites de output (400k chars), limite de arquivo (256 MiB). Nenhum motor GPU utilizado; GameGuard preservado. |
| Persistência | Registro no `opencode.json` + instalador reproduzível + rollback; checkpoint no SurrealDB com `verified_readback=true`. |

## Testes

- `pytest tests --basetemp=.pytesttmp -q` → **18/18 PASS** (execução final consolidada).
- `pytest tests/test_policy_unit.py tests/test_audit_concurrency.py -q` → **5/5 PASS** (portáteis, CI).
- CI no GitHub: **2 execuções `unit` PASS** (10s e 15s).
- `tests/mcp_transport_smoke.py` → **PASS**.
- `reverse_health` via harness: 15 tools, `mode=read-only`, auditoria `chain_intact=true` (51 entradas).
- Nota: em uma instância stdio antiga do harness, a sonda de versão de Ghidra/Rizin/rz-bin retornou `VERSION_TIMEOUT` sob contenção de RAM; as mesmas ferramentas foram validadas como `INSTALLED` em sondas diretas e o parser nativo/Rizin operaram normalmente.

## Limitações que impedem homologação total

- **Hermes → Ultron → motor**: **homologado em W09** — sessão one-shot e tarefa Kanban `t_d1a80857` (`runs`: 1 reclaimed, 1 completed) chamaram 3 ferramentas `reverse_*` e gravaram `receipts/W09-hermes-result.json`. Os audit IDs da sessão one-shot ficaram no log legado (processo iniciado antes da migração para v2); ambas as correntes são íntegras.
- **Ghidra em descompilação C**: **homologado em W10** (`ev_1852c99360e882fa7577461408b572ba559be98e47efc9e0da4ab3cf5e46326c`); IDA Pro permanece sem licença confirmada.
- **YARA nativo / Detect It Easy / Cutter / ilspycmd**: ausentes; comportamento `UNAVAILABLE` homologado, não a ferramenta em si.
- **Nenhuma aquisição paga**: IDA Pro permanece apenas avaliado (instaladores presentes, sem licença confirmada).
