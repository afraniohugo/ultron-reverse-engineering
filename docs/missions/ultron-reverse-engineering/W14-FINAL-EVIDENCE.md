# W14 — Evidências finais, limitações e registro

**Data:** 2026-11-28 | **Versão:** v0.1.0

## Evidências consolidadas

| Item | Evidência |
|---|---|
| MCP operacional | 15 ferramentas `reverse_*`; comunicação stdio real (protocolo `2025-11-25`); smoke PASS |
| Ghidra/REA | descompilação C real de `main` em `hello_v1.exe`, evidence ID `ev_1852c99360e882fa7577461408b572ba559be98e47efc9e0da4ab3cf5e46326c` (W10) |
| Estabilidade | cache de versões 9/9 `INSTALLED`→`CACHED`; instâncias stale encerradas; auditoria v2 íntegra (W11) |
| Segurança | allowlist, somente leitura, redação, lock interprocessos, circuit breaker, backoff (W06/W11/W12) |
| Testes | 18/18 PASS após as mudanças de W10/W11 (regressão justificada) |
| CI | GitHub Actions `unit` PASS (múltiplas execuções) |
| PR | #1 `OPEN`, `MERGEABLE`, revisão humana pendente (W12) |
| Skill | distribuída para OpenCode, Hermes, Codex, Gemini, Copilot, Ultron Next; ChatGPT via Handoff (W13) |
| Hermes | invocação real concluída: 2 ferramentas `mcp__ultron_reverse_engineering__reverse_*`, audit IDs `8510679c9e9e8ae0`/`acec8c4f6080f5c2`, `receipts/W09-hermes-result.json` (W09) |
| Auditoria | duas correntes íntegras: legado `entries=2` (Hermes) e v2 `entries=19` (OpenCode/CI) |

## Registro no SurrealDB

Chave: `ultron_reverse_engineering:mission_20261128` (namespace `afrantech`, DB `core`). Checkpoints gravados com `enqueue_checkpoint` + `flush_queue` e verificados por read-after-write. Registro final de homologação com o desfecho W09 gravado após a invocação real do Hermes.

## GitHub Projects #6

- Item `PVTI_lAHOBKS4_c4Bs7_KzhMjq8I` (PR #1) vinculado ao projeto **AFRANTECH Operations** #6.
- Status do item: `Revisão` (gate de merge humano preservado).

## Limitações finais

- DeepSeek Harness: sem registro local de skill/MCP descoberto; não homologado.
- IDA Pro / Detect It Easy / Cutter / YARA nativo / `ilspycmd`: não instalados ou sem licença; reportados como `UNAVAILABLE`.
- Nenhuma execução de binário desconhecido; nenhum bypass de GameGuard/QA.
- Merge do PR #1 não executado por agente (governança).
