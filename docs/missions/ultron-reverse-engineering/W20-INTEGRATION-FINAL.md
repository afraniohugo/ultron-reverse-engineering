# W20 — Integração operacional final (ChatGPT / ChatGPT Work / Ultron Next)

**Data:** 2026-11-28 | **Resultado:** PASS com uma ressalva de proveniência documentada

## 1. Handoff recuperado

`inbox/20261128_HERMES_002.md` recuperado. Até a execução desta missão não havia resposta em `outbox/`. Registro de validação gravado em `outbox/20261128_CHATGPT_002.md` com proveniência explícita (`de: hermes`), sem personificar o ChatGPT web.

## 2. Chamada real pela ponte autorizada

Agente autenticado com conta ChatGPT (Codex CLI, `provider: openai`, modelo `gpt-6-luna`, sessão `01a22287-7e45-7e22-9d45-a9da297a6c03`) executou, via ferramenta `exec`:

```
python "E:\IA LOCAL\GitHub\ultron-reverse-engineering\reverse_cli.py" --tool reverse_detect_binary --path "E:\IA LOCAL\GitHub\ultron-reverse-engineering\samples\hello_v2.exe" --authorization own
```

Resultado: `ok=true`, SHA-256 `89a590e7d45f3c253453400bc797e780e79de4811da43440aab1032e396cc7ca`, PE32+ x86-64, 18 seções, **audit_id `e8f8010031771e1e`**. Stdout integral em `receipts/W20-chatgpt-bridge-cli-output.txt`.

## 3. Exposição controlada no Ultron Next

Implementada como módulo isolado `install/ultron-next/reverse-engineering.mjs`:

- 15 ferramentas `ultron_reverse_*` no catálogo nativo; escopo **READ** para análise e **WRITE** apenas para `reverse_generate_report`.
- Ponte via `reverse_cli.py` (mesma allowlist/redação/auditoria do MCP), `spawn` sem shell, timeout 180 s, limite de saída 2 MiB, argumentos filtrados.
- `tools.mjs` patchado com import, `...REVERSE_SCOPES` e `...reverseToolSpecs(spec)`.
- Aplicação elevada por tarefa SYSTEM **única** (`UltronRePatchW20`), removida após uso. Backup em `C:\ProgramData\UltronCommander\state\backups\w20-ultron-re-*`.
- Correção de ambiente: SYSTEM não herdava site-packages do Python; a ponte agora usa ambiente controlado explícito.
- Receipt: `receipts/W20-ultron-next-patch.json`.

## 4. Homologação SYSTEM e USER

| Sessão | Autenticação | Ferramenta chamada | audit_id | Evidência |
|---|---|---|---|---|
| SYSTEM :8765 | `oauth:parity-verify` (admin, token temporário emitido localmente e removido) | `ultron_reverse_detect_binary` | `3584b9d4879df993` | `receipts/W20-system-mcp-call.json` |
| USER :8768 | `ops-gateway` | `ultron_reverse_detect_binary` | `262730eb9221c737` | `receipts/W20-user-mcp-call.json` |

`tools/list`: 15 ferramentas `ultron_reverse_*` em ambas. Nenhuma chamada executou o alvo.

## 5. Codex (ChatGPT Work) — chamada MCP real

`codex exec --skip-git-repo-check -c approval_policy="never"` com prompt para chamar `reverse_detect_binary` do MCP `ultron-reverse-engineering`. Resultado `ok=true`, audit_id `e10f81751c8f468e`, SHA-256 conferido. Saída em `receipts/W20-codex-cli-output.txt`.

## 6. Auditoria de arquitetura versionada

- Patch isolado em branch `feat/ultron-re-health-audit` do `afrantech-hermes`, commit `2e63e66` (50 inserções apenas), PR **#652**.
- Worktree `E:\IA LOCAL\GitHub\wt-ultron-re-health-audit-20261128` criada a partir de `main`; branch `pr-294` restaurada do backup — nenhuma interferência.
- Sonda ao vivo: `ultron_reverse_health` `ok=true`, `tool_count=15`, `protocol=2025-11-25` em `services\architecture_audit\latest.json`.

## 7. Segurança e rollback

- GameGuard, AI Router e serviços produtivos preservados; nenhum daemon/cron recorrente criado (tarefa SYSTEM única removida).
- Tokens temporários removidos.
- Rollback do patch Ultron Next: restaurar `tools.mjs` do backup `w20-ultron-re-*` e remover `src/reverse-engineering.mjs`; reiniciar :8765/:8768 (supervisor). Rollback do auditor: revert do PR #652.

## Ressalva de proveniência

O ChatGPT **web** não respondeu ao Handoff dentro da janela desta missão; a evidência de "ChatGPT" é o agente Codex autenticado com conta ChatGPT (ChatGPT Work), que executou a ponte e o MCP. Não foi inventada resposta do ChatGPT web.
