# W09 — Invocação real Hermes → MCP → motor → resultado

**Data:** 2026-11-28 | **Resultado:** PASS (homologado)

## Cadeia demonstrada

`Hermes Agent (CLI one-shot, config.yaml) → mcp__ultron_reverse_engineering__reverse_* → parser PE nativo / Rizin → JSON de evidência + auditoria`

## Evidência

- Comando executado: `hermes -z "<brief>" --cli --yolo` com o prompt em `W09-HERMES-BRIEF.md`, lendo `C:\Users\Afranio\AppData\Local\hermes\config.yaml` (onde o servidor `ultron_reverse_engineering` foi registrado em `mcp_servers`).
- Resultado gravado pelo próprio Hermes em `receipts/W09-hermes-result.json` (`status: COMPLETED`, `timestamp 2026-11-28T01:12:00-03:00`).
- Ferramentas chamadas (confirmado no JSON): `mcp__ultron_reverse_engineering__reverse_detect_binary` e `mcp__ultron_reverse_engineering__reverse_analyze_dll`.
- SHA-256 do alvo: `c1f1d8f1d361efec895ea47e993314203154d5d76ef28beb7a7d9a32f52d6522` (idêntico ao registrado pelo OpenCode).
- Detecção reportada: `PE|PE32+|x86-64|18 sections`.
- Audit IDs da sessão one-shot: `8510679c9e9e8ae0` e `acec8c4f6080f5c2` (log legado).
- Audit IDs canônicos da tarefa Kanban (versão final de `receipts/W09-hermes-result.json`): `6d23e7ccd396138f`, `5ab600d9d76d0b0a`, `7a4c8aeebcf96675` (todos presentes em `reverse-audit-v2.jsonl`).
- Nenhum binário foi executado; nenhum serviço produtivo alterado.

## Rastreabilidade da auditoria

A sessão one-shot carregou `policy.json` **antes** da migração para `reverse-audit-v2.jsonl`; por isso seus dois registros estão em `audit/reverse-audit.jsonl` (legado). O worker do Kanban, iniciado depois, gravou os 3 registros canônicos em `audit/reverse-audit-v2.jsonl`. **Ambas as correntes foram verificadas como íntegras** (`entries=2` e `entries=23`, `chain_intact=true`). Isso é uma decorrência de ciclo de vida de instância stdio, não perda de evidência.

## Nuance no campo `import_count`

O agente Hermes gravou `import_count=9`, que corresponde ao número de **bibliotecas vinculadas** retornadas por `reverse_dependency_analysis`/`reverse_analyze_dll`. A contagem de imports de funções do mesmo artefato é 46. O valor bruto está preservado no JSON do Hermes; nenhum resultado foi reescrito.

## Tarefa Kanban — segunda prova independente

A tarefa `t_d1a80857` (`afrantech-operacoes`) foi criada com idempotency key `ultron-re-w09-20261128`. `hermes kanban runs t_d1a80857` registra 2 execuções: a primeira `reclaimed` (`stale_lock=OptimusPrime:20768`, recuperação automática) e a segunda **`completed`** em 7 minutos. Status final: `done`, `completion_contract=local-only`, `last_failure_error=null`. Resumo da execução: 3 ferramentas do MCP (`detect`, `analyze_dll`, `generate_report`), nenhuma delas executou o alvo, JSON de recebimento validado e relatório em `reports/reverse-report-e4e96029e02fe6f1.md`.

Isso confirma a cadeia por **dois caminhos independentes** (CLI one-shot e dispatcher Kanban), sem worker órfão ou duplicado ao final.
