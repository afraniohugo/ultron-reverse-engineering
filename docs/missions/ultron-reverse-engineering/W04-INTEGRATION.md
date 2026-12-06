# W04 — Integração com o ecossistema AFRANTECH

**Data:** 2026-11-28 | **Evidência:** `receipts/W04-mcp-registration.json`

## OpenCode ✅ HOMOLOGADO

- Servidor registrado em `<USERPROFILE>\.config\opencode\opencode.json` como `ultron-reverse-engineering` (backup atômico em `backups/opencode.json.bak_*`).
- O harness carregou as **15 ferramentas** em tempo real (system-update do Code Mode).
- Comunicação MCP real validada: protocolo `2025-11-25`, `initialize` → `list_tools` → `call_tool`, 15 tools, `reverse_health` ok, `reverse_detect_binary` = PE.
- Delegação viva do agente: `open_code → ultron-reverse-engineering → Rizin/parser nativo → resposta + audit_id`.

## Hermes Agent / <local-orchestrator> ✅ HOMOLOGADO (ver W09)

- O orquestrador Hermes emitiu o goal; o MCP foi registrado em `<USERPROFILE>\AppData\Local\hermes\config.yaml` (`mcp_servers.ultron_reverse_engineering`) e a skill em `skills.external_dirs`.
- Invocação viva homologada em W09: `mcp__ultron_reverse_engineering__reverse_*` executadas por sessão Hermes one-shot e pelo dispatcher Kanban (`t_d1a80857`, 3 ferramentas, relatório gerado).
- `APRENDIZADOS.md` **não foi alterado** (escrita exclusiva do Hermes). Checkpoint estruturado gravado no SurrealDB com `source=opencode/goal-ultron-reverse-engineering` para consumo do Hermes.
- Nenhum serviço <local-orchestrator>, auto-start, supervisor ou GameGuard foi modificado.

## AI Router ✅ POLÍTICA LOCAL-FIRST (router não modificado)

- Todos os motores são locais; nenhuma chamada de nuvem é feita pelo MCP.
- Regra documentada: usar IA local para interpretação de evidências; escalar para nuvem somente quando a política do AI Router autorizar e houver necessidade (correlação complexa). Nenhuma credencial é exposta em relatórios.

## SurrealDB ✅ HOMOLOGADO

- `checkpoint_queue.enqueue_checkpoint` + `flush_queue`.
- Registro: `ultron_reverse_engineering:mission_20261128`, chave `ultron-reverse-engineering-w01-w07-checkpoint`.
- Resultado: `processed=1`, `synced=1`, `remaining=0`, `verified_readback=true`, `attempt=1`.

## GitHub Projects #6 — ver W08

Issue de acompanhamento criada e vinculada ao Project #6 após a publicação do repositório (registrada em `receipts/W08-github.json`).

## Skills reutilizáveis ✅ REGISTRADAS

- `<LOCAL_ROOT>\skills-compartilhadas\ultron-reverse-engineering\SKILL.md` — metodologia de uso seguro das 15 ferramentas (somente leitura, autorização, motores, limitações).
