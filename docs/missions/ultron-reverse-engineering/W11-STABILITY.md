# W11 — Estabilidade: VERSION_TIMEOUT e instâncias stdio

**Data:** 2026-11-28 | **Resultado:** PASS (com mitigação documentada)

## Problema

Em uma instância stdio antiga do MCP (PIDs 2428 e 94772, criadas antes da correção da auditoria), as sondas de versão de Ghidra/Rizin/rz-bin retornavam `VERSION_TIMEOUT` sob contenção de RAM, e gravações concorrentes dessa instância corrompiam a corrente de auditoria (`broken_at=52`).

## Mitigações aplicadas

1. **Cache de sondas de versão** (`engines.py`): TTL de 3600 s. `probe(force=True)` mede novamente; chamadas seguintes reportam `CACHED`. Se a sonda expirar mas existir valor verificado, o status é `CACHED_TIMEOUT_FALLBACK` com o último valor — nunca `VERSION_TIMEOUT` sem contexto.
   - Validação real: 9/9 motores `INSTALLED` no force; 9/9 `CACHED` na chamada seguinte.
2. **Identidade de instância** (`reverse_health`): `instance_id`, `pid`, `started_utc`, `uptime_s` permitem distinguir instâncias stdio e detectar processos obsoletos.
3. **Isolamento de stdin** (`engines.py`): `stdin=subprocess.DEVNULL` impede que motores herdem o pipe JSON-RPC.
4. **Higiene de instâncias**: as duas instâncias stale (código antigo) foram encerradas; nenhum daemon próprio existe. Instâncias novas são criadas sob demanda pelo cliente MCP.
5. **Isolamento da auditoria**: log corrompido arquivado em `audit/reverse-audit.broken-*.jsonl`; novo caminho `audit/reverse-audit-v2.jsonl`. Corrente v2 verificada `entries=2`, `chain_intact=true` após smoke de transporte.

## Gerenciamento de instâncias stdio

- O MCP é um servidor **stdio sob demanda**, registrado em OpenCode/Hermes/Codex/Copilot. Não há processo residente próprio, timer ou supervisor adicional.
- Múltiplas instâncias podem coexistir porque cada cliente MCP abre sua própria conexão; a identidade por instância e o lock interprocessos da auditoria tornam isso seguro.
- Instâncias obsoletas (código anterior ao lock) são o único caso problemático identificado; a mitigação é encerrá-las e migrar o log, não matar workers de produção.

## Preservação

Nenhum serviço AFRANTECH, GameGuard, AI Router ou <local-orchestrator> foi reiniciado ou alterado.
