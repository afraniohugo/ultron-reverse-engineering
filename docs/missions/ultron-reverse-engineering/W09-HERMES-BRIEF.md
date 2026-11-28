# W09 — Invocação real Hermes → Ultron RE MCP → motor

**Executor:** Hermes Agent (via Kanban `afrantech-operacoes`)  
**Alvo (próprio, somente leitura):** `E:\IA LOCAL\GitHub\ultron-reverse-engineering\samples\hello_v1.exe`

## Passos obrigatórios

1. Use as ferramentas do servidor MCP `ultron_reverse_engineering` (nomes `mcp__ultron_reverse_engineering__reverse_*`).
2. Chame `reverse_detect_binary` no alvo.
3. Chame `reverse_analyze_dll` no alvo.
4. Chame `reverse_generate_report` no alvo (`format=md`).
5. Grave um JSON com: `tools_called`, `sha256`, `detection_format`, `import_count`, `report_path`, `audit_ids` em:
   `E:\IA LOCAL\GitHub\ultron-reverse-engineering\receipts\W09-hermes-result.json`
6. Marque a tarefa como concluída.

## Restrições

- Não executar o binário alvo como processo; todas as ferramentas são somente leitura.
- Não modificar GameGuard, AI Router, Ultron Next, ComfyUI ou qualquer serviço produtivo.
- Não incluir credenciais no resultado.
- Se alguma ferramenta estiver indisponível, registrar o erro exato em vez de inventar resultado.
