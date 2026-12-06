# W13 — Skill disponível para agentes autorizados

**Data:** 2026-11-28 | **Receipt:** `receipts/W13-skill-distribution.json`

| Agente | Mecanismo | Estado |
|---|---|---|
| OpenCode | `opencode.json` → `skills: <LOCAL_ROOT>/skills-compartilhadas` (descoberta por diretório) | ✅ skill carregada no harness |
| Hermes Agent | `config.yaml` → `skills.external_dirs` inclui a biblioteca compartilhada + MCP registrado em `mcp_servers.ultron_reverse_engineering` | ✅ doc e ferramentas disponíveis |
| <local-orchestrator> (plugin OpenCode) | herda `opencode.json` | ✅ |
| <local-orchestrator> (índice nativo) | `...\<local-orchestrator>\workspace\skills\ultron-reverse-engineering.md` com frontmatter `name/description/version/tags/updated_at` | ✅ arquivo plano criado |
| Codex | cópia em `.codex\skills\...` + `[mcp_servers.ultron-reverse-engineering]` em `config.toml` | ✅ TOML validado |
| Gemini CLI / Antigravity | cópia em `.gemini\skills\...` + grant `read_file(...)` em `config.json` | ✅ JSON validado |
| GitHub Copilot | cópia em `.copilot\skills\...` + servidor em `.copilot\mcp-config.json` | ✅ JSON validado |
| `.agents\skills` | cópia byte-identica para harness genérico | ✅ hash validado |
| ChatGPT | aviso no Handoff Hermes `inbox/20261128_ULTRON_RE_SKILL.md` (somente leitura; sem registro local de skill) | ✅ aviso entregue |
| DeepSeek Harness | nenhum diretório/registro de skill ou MCP descoberto no host | ⚠️ **não homologado** — acesso apenas via conhecimento compartilhado |

## Validação

- 10 alterações aplicadas pelo instalador idempotente `install/distribute_skill.py`, todas com backup em `backups/skill-distribution/`.
- SKILL.md SHA-256 idêntico nas 4 cópias; JSON/TOML/YAML analisados com sucesso.
- `APRENDIZADOS.md` **não foi alterado** (escrita exclusiva do Hermes); recibo de implantação criado na biblioteca compartilhada.
