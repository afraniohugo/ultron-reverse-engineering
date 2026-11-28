

## 28/11/2026 — Ultron RE v0.1.0 implantado em produção (P0)
- Origem: opencode
- O que aconteceu: PR #1 mergeado com aprovação humana explícita (`8e6499ce`); `main` atualizado (`2579896`), CI PASS. Instaladores idempotentes reexecutados; watchdog de morte do pai em `mcp_server.py` eliminou 3 instâncias stdio órfãs (teste com 0 resíduos). Hermes executou `reverse_analyze_executable` em `hello_v2.exe` (audit `b2e8d9dca3e23eda`); OpenCode executou `reverse_detect_binary` + `reverse_generate_report` (audits `fae0e81f4cd51b53`, `e8c0e2128a973696`). Auditoria v2: 32 entradas, corrente íntegra. Project #6 item `PVTI_lAHOBKS4_c4Bs7_KzhMjq8I` em Done.
- Decisão: manter MCP sob demanda (sem daemon), preservar GameGuard/AI Router/serviços produtivos e o gate humano de merge; usar motores locais e open source.
- Aberto: validação operacional de ChatGPT/ChatGPT Work e Ultron Next SYSTEM/USER; integração de health ao monitoramento AFRANTECH; DeepSeek sem harness compatível local.
- Receipts: `E:\IA LOCAL\GitHub\ultron-reverse-engineering\docs\missions\ultron-reverse-engineering\W15-INTEGRATION.md`, `W16-PRODUCTION.md`, `receipts\W17-hermes-production.json`, `receipts\W17-opencode-production.json`. (Registro inserido por OpenCode com proveniência explícita; curadoria final permanece com Hermes conforme regra de escrita.)
