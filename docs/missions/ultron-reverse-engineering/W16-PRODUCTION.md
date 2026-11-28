# W16 — Implantação em produção

**Data:** 2026-11-28 | **Resultado:** PASS

## Instalação/atualização

- `install/install.ps1`: **INSTALL_OK**, smoke MCP PASS (15 tools, detecção PE).
- `install/register_hermes_mcp.py`: `ALREADY_REGISTERED` (config.yaml íntegro).
- `install/distribute_skill.py`: idempotente; recibo de implantação atualizado na biblioteca compartilhada.

## Disponibilidade e permissões

| Harness | Registro | Verificação |
|---|---|---|
| OpenCode | `opencode.json` → `mcp.servers.ultron-reverse-engineering` | `True` |
| Hermes | `config.yaml` → `mcp_servers.ultron_reverse_engineering` | `True` |
| Codex | `config.toml` → `[mcp_servers.ultron-reverse-engineering]` | `True` |
| Copilot | `mcp-config.json` → `mcpServers.ultron-reverse-engineering` | `True` |

O MCP é local stdio; não expõe porta de rede, portanto não requer credenciais adicionais. A autorização é a do próprio harness e a política de allowlist do `policy.json`.

## Reinício controlado

1. Encerradas **4 instâncias stdio** obsoletas do MCP (apenas esse servidor; nenhum serviço AFRANTECH).
2. Nova sessão stdio iniciada pelo smoke: `initialize` → 15 tools → `reverse_health` ok → `reverse_detect_binary` = PE.
3. Após o término do cliente: **0 processos residuais**.

## Ausência de duplicidade

Nenhum daemon, timer, cron ou novo supervisor foi criado. O servidor é iniciado sob demanda pelo cliente MCP. Um watchdog de morte do pai em `mcp_server.py` garante que instâncias órfãs se encerrem sozinhas (validado: 3 órfãos encontrados, watchdog adicionado, novo teste com 0 resíduos).

## Commit de produção

`2579896` em `main` — `fix: stdio parent watchdog and W17 production evidence`.
