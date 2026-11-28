# W17 — Homologação operacional real por harness

**Data:** 2026-11-28 | **Alvo:** `samples/hello_v2.exe` (próprio, somente leitura)

| Harness | Chamada real | Evidência | Resultado |
|---|---|---|---|
| Hermes Agent | `mcp__ultron_reverse_engineering__reverse_analyze_executable` | `receipts/W17-hermes-production.json`, audit `b2e8d9dca3e23eda` | ✅ OK |
| OpenCode | transporte stdio: `reverse_detect_binary` + `reverse_generate_report` | `receipts/W17-opencode-production.json`, audits `fae0e81f4cd51b53` / `e8c0e2128a973696`, relatório `reports/reverse-report-3ffcb38e2a1c2456.md` | ✅ OK |
| Codex / "ChatGPT Work" | registro stdio em `.codex\config.toml` | ponte CLI `reverse_cli.py` executada localmente, `receipts/W17-chatgpt-bridge.json`, audit `a81e17aa81bd0cfd` | ⚠️ config + ponte validados; chamada MCP dentro do Codex não observada nesta sessão |
| ChatGPT (conector Ultron Next HTTPS) | `tools/call reverse_health` em :8765 e :8768 | `TOOL_NOT_FOUND`; catálogos 49/94 ferramentas, nenhuma `reverse_*` | ❌ **não disponível diretamente** |
| Ultron Next SYSTEM/USER | `tools/list` + `ultron_delegate_list` | 0 ferramentas `reverse_*`; delegate é allowlist fixa de 64 tools, sem passthrough de MCP externo | ❌ não expõe o RE MCP |
| DeepSeek Harness | nenhum registro local de skill/MCP encontrado | varredura em `C:\Users\Afranio` e `C:\ProgramData` | ⚠️ não aplicável/não homologado |

## Ponte operacional para ChatGPT

Como o ChatGPT **já possui** `ultron_shell` com escopo `exec` (140 chamadas reais registradas em `chatgpt-connector-report.json`), foi criada a ponte CLI `reverse_cli.py`, que chama as **mesmas funções** do MCP — mesma allowlist, redação e auditoria:

```
python "E:\IA LOCAL\GitHub\ultron-reverse-engineering\reverse_cli.py" \
  --tool reverse_detect_binary \
  --path "E:\IA LOCAL\GitHub\ultron-reverse-engineering\samples\hello_v2.exe"
```

Execução local validada: `ok=true`, `format=PE`, SHA-256 `89a590e7...`, audit `a81e17aa81bd0cfd` (`receipts/W17-chatgpt-bridge.json`). A ponte foi enviada ao ChatGPT via Handoff `inbox/20261128_HERMES_002.md`, com pedido de resposta em `outbox/20261128_CHATGPT_002.md`. **Sem resposta no outbox, a confirmação do lado ChatGPT permanece pendente** — não é declarado como homologado.

## Observações de segurança

- Nenhum binário foi executado como processo.
- Nenhum token foi exposto; apenas caminhos de arquivos de token foram referenciados na investigação.
- Nenhuma configuração do Ultron Next foi alterada: o conector permanece com seu catálogo e allowlist originais.
