

## 28/11/2026 — W20: integração operacional Ultron RE com ChatGPT/Ultron Next
- Origem: opencode
- O que aconteceu: 15 ferramentas `ultron_reverse_*` expostas no catálogo nativo do Ultron Next via módulo isolado e ponte CLI; chamadas MCP reais nas sessões SYSTEM (`3584b9d4879df993`) e USER (`262730eb9221c737`); Codex autenticado com conta ChatGPT chamou o MCP (`e10f81751c8f468e`) e a ponte CLI (`e8f8010031771e1e`); resposta de validação registrada no outbox do Handoff; sonda `ultron_reverse_health` versionada em `afrantech-hermes#652` (commit `2e63e66`) a partir de worktree, sem interferir `pr-294`; tarefa elevada única removida e tokens temporários apagados.
- Decisão: manter exposição controlada com escopo READ para análise e WRITE apenas para geração de relatório; preserve autenticação, allowlist e auditoria da ponte; não personificar resposta do ChatGPT web.
- Aberto: confirmação direta do ChatGPT web no projeto Handoff; DeepSeek sem harness compatível; ferramentas opcionais ausentes (YARA/DIE/Cutter/IDA).
- Receipts: `E:\IA LOCAL\GitHub\ultron-reverse-engineering\docs\missions\ultron-reverse-engineering\W20-INTEGRATION-FINAL.md`, `receipts\W20-*.json`, `receipts\W20-*-output.txt`. (Entrada escrita por OpenCode com proveniência explícita; curadoria final permanece com Hermes.)
