## Objetivo

Ultron Reverse Engineering v0.1.0 — MCP de análise reversa autorizada, somente leitura, auditada e integrada ao ecossistema AFRANTECH.

## Homologação final (W01–W14)

- **W01/W02:** toolchain RE já instalada no host (Ghidra 12.1.4, Rizin 0.9.1, JADX 0.7.1, APKTool 3.0.3, JDK 21, WABT, Wireshark, MinGW) — **zero reinstalação**.
- **W03/W04:** 15 ferramentas `reverse_*`; política de allowlist, redação de segredos, auditoria SHA-256 com lock interprocessos, circuit breaker/backoff/concorrência. MCP registrado em OpenCode e Hermes; comunicação stdio real (protocolo `2025-11-25`).
- **W09:** invocação real **Hermes → MCP → motor → resultado** por dois caminhos: sessão one-shot e dispatcher Kanban (`t_d1a80857`, 3 ferramentas, `receipts/W09-hermes-result.json`).
- **W10:** descompilação C real com Ghidra 12.1.4 via REA (`ev_1852c99360e882fa7577461408b572ba559be98e47efc9e0da4ab3cf5e46326c`).
- **W11:** cache de versões, identidade de instância stdio, encerramento de instâncias stale, auditoria v2 íntegra.
- **W12:** gates de segurança verificados; CI PASS; nenhum merge automático.
- **W13:** skill distribuída a OpenCode, Hermes, Codex, Gemini, Copilot, <local-orchestrator> e aviso Handoff para ChatGPT.
- **W14:** checkpoint final no SurrealDB (`verified_readback=true`), Project #6 em `Revisão`.

## Qualidade

- 18/18 testes locais PASS após regressão; CI GitHub PASS (14 s e 19 s).
- Auditorias legada (2 entradas) e v2 (19 entradas) com corrente íntegra.
- Nenhum alvo executado como processo; nenhuma credencial em relatórios; GameGuard/AI Router/serviços produtivos preservados.

## Limitações declaradas

- Merge depende de revisão humana (governança).
- YARA nativo, Detect It Easy, Cutter, `ilspycmd` e licença IDA Pro indisponíveis — reportados como `UNAVAILABLE`.
- DeepSeek Harness sem registro local descoberto; não homologado.

## Checklist

- [x] Instalador reproduzível + rollback
- [x] CI portátil
- [x] Skill para agentes autorizados
- [x] Documentação W01–W14 + receipts
