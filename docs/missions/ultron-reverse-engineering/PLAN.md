# PLAN — Ultron Reverse Engineering (P1)

**Origem:** `/goal` Hermes → OpenCode | **Criado:** 2026-11-28 | **Repo:** `E:\IA LOCAL\GitHub\ultron-reverse-engineering`

## Princípios

OPEN SOURCE FIRST → CÓDIGO PRÓPRIO → IA LOCAL → INTEGRAÇÃO HERMES/ULTRON.
Nenhuma reinstalação de ferramenta já presente (W01). Nenhum binário desconhecido executado. Nenhum bypass de GameGuard/QA.

## Escopo por workstream

| WS | Entregável | Critério de aceite | Estado |
|---|---|---|---|
| W01 | `W01-INVENTORY.md` | Memória recuperada, ferramentas e MCPs mapeados, zero duplicação | DONE |
| W02 | `install/install.ps1` + `rollback.ps1` + `W02-VALIDATION.md` | Validar toolchain existente, versões, licenças, integridade; instalador reproduzível para o MCP (não para motores duplicados) | TODO |
| W03 | `src/ultron_reverse_engineering/` + `mcp_server.py` + 15 tools | MCP modular, adaptadores por motor, timeout/backoff/circuit breaker/concorrência, isolamento de arquivos, auditoria | TODO |
| W04 | Registro no `opencode.json` + docs de integração Hermes/Ultron/AI Router/SurrealDB/Project #6 | Ferramentas visíveis aos agentes autorizados; seleção automática de motor | TODO |
| W05 | Casos de uso homologados com artefatos próprios | 9 casos do goal com evidência | TODO |
| W06 | `policy.py` + testes de negação | Somente leitura, allowlist, sem execução de alvo, redação de segredos | TODO |
| W07 | `W07-HOMOLOGATION.md` + receipts | MCP real, estática, descompilação, metadados, comparação, delegação, falha/recuperação, sem duplicidade, CPU/RAM, persistência | TODO |
| W08 | PR + CI + skills + SurrealDB + Project #6 + release | Código no GitHub, PR/CI, docs, release versionada | TODO |

## Arquitetura do MCP (W03)

```
mcp_server.py (stdio, SDK oficial mcp)
└── ultron_reverse_engineering/
    ├── server.py        # 15 tools reverse_*, envelope uniforme
    ├── policy.py        # allowlist, read-only, autorização, redação
    ├── audit.py         # JSONL com corrente SHA-256
    ├── resilience.py    # CircuitBreaker, backoff, semaphore, timeout
    ├── engines.py       # registry: versões, licenças, saúde
    └── adapters/
        ├── detect.py    # PE/ELF/APK/DEX/MachO/WASM (puro Python)
        ├── strings.py   # extração + redação (puro Python)
        ├── rizin.py     # imports/exports/functions/disasm/decompile
        ├── jadx.py      # APK/DEX → Java
        ├── apktool.py   # manifest/permissões
        ├── ilspy.py     # .NET (opcional)
        ├── rea.py       # ponte opcional para REA MCP (deep analysis)
        └── yara.py      # YARA opcional + fallback de padrões
```

## Riscos e limitações conhecidas

- Ghidra headless é pesado (startup ~minutos); usar Rizin como motor rápido e Ghidra/REA sob demanda, com circuit breaker.
- YARA/DIE/Cutter/ilspycmd ausentes: declarar `UNAVAILABLE` com fallback honesto, não inventar resultado.
- `provider.no-route` do OpenCode `:18896` é pré-existente e fora do escopo desta missão (não alterar).
- GPU Arc B580 em HOLD: nenhum motor desta missão usa GPU.
- Escrita em `APRENDIZADOS.md` é exclusiva do Hermes: registrar receipts locais e propor entrada, sem escrever diretamente.

## Checkpoints

Cada WS grava `receipts/<ws>-<timestamp>.json`. `STATE.md` é atualizado ao fim de cada WS. Nenhuma conclusão sem evidência.
