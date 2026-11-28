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
- Audit IDs: `8510679c9e9e8ae0` e `acec8c4f6080f5c2`.
- Nenhum binário foi executado; nenhum serviço produtivo alterado.

## Rastreabilidade da auditoria

O processo MCP iniciado pelo Hermes carregou `policy.json` **antes** da migração para `reverse-audit-v2.jsonl`; por isso seus dois registros estão em `audit/reverse-audit.jsonl` (legado), enquanto os processos posteriores usam `audit/reverse-audit-v2.jsonl`. **Ambas as correntes foram verificadas como íntegras** (`entries=2` e `entries=19`, `chain_intact=true`). Isso é uma decorrência de ciclo de vida de instância stdio, não uma perda de evidência.

## Nuance no campo `import_count`

O agente Hermes gravou `import_count=9`, que corresponde ao número de **bibliotecas vinculadas** retornadas por `reverse_dependency_analysis`/`reverse_analyze_dll`. A contagem de imports de funções do mesmo artefato é 46. O valor bruto está preservado no JSON do Hermes; nenhum resultado foi reescrito.

## Tarefa Kanban

A tarefa `t_d1a80857` (`afrantech-operacoes`) foi criada com idempotency key `ultron-re-w09-20261128` e chegou ao estado `running` com `session_id local-9e98d59c...` pelo dispatcher embutido. A prova definitiva de invocação vem da sessão one-shot acima, que concluiu e produziu o arquivo de evidência.
