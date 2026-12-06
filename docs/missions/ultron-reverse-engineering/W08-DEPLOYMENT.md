# W08 — Implantação

**Data:** 2026-11-28 | **Repositório:** https://github.com/afraniohugo/ultron-reverse-engineering

## Código e CI

- Commit base em `main`: `61af3ca` — `feat: Ultron Reverse Engineering MCP (15 tools, read-only, audited)`.
- Branch de implantação: `feat/ultron-re-w08-deployment`.
- CI: `.github/workflows/ci.yml` — Python 3.12, `mcp` + `pytest`, testes portáteis (`test_policy_unit.py`, `test_audit_concurrency.py`) e `compileall`.
- **CI real: 2 execuções PASS** (`unit` 10s e 15s) em https://github.com/afraniohugo/ultron-reverse-engineering/actions.
- O CI não depende dos motores locais do OptimusPrime; testes que exigem Ghidra/Rizin/JADX ficam homologados apenas no host.
- PR #1 aberto para revisão humana; **nenhum merge automático** executado.

## Registro no Project #6

Issue/PR de acompanhamento vinculada ao Project **#6 — AFRANTECH Operations** (`afraniohugo`). Receipt em `receipts/W08-github.json`.

## Release

`v0.1.0` — primeira release versionada do MCP, criada a partir de `main` com notas descrevendo escopo, segurança, motores e limitações. Receipt em `receipts/W08-github.json`.

## Skills reutilizáveis

- OpenCode/Hermes: `<LOCAL_ROOT>\skills-compartilhadas\ultron-reverse-engineering\SKILL.md` (carregada e visível no harness).
- Metodologia: W01 (inventário), W02 (validação), W04 (integração), W05 (casos de uso), W06 (política/testes), W07 (homologação).

## Persistência e inicialização sob demanda

- Servidor stdio registrado no `opencode.json`; iniciado somente quando um agente chama uma ferramenta `reverse_*`.
- Instalador `install.ps1` idempotente; `rollback.ps1` restaura configuração anterior.
- Nenhum daemon, cron ou kanban paralelo foi criado (conforme `EXPERIENCIA-COLETIVA.md`).

## Não alterado (preservação)

- Hermes/<local-orchestrator> services, auto-starts, AI Router de produção, GameGuard, site AFRANTECH, ComfyUI/GPU.
- `APRENDIZADOS.md` (escrita exclusiva do Hermes) — checkpoint enviado via SurrealDB para consumo do orquestrador.
