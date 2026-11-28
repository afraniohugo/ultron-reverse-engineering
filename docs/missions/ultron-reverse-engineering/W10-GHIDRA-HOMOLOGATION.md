# W10 — Descompilação avançada Ghidra/REA homologada

**Data:** 2026-11-28 | **Resultado:** PASS

## Evidência

Artefato próprio: `samples/hello_v1.exe` (SHA-256 `c1f1d8f1d361efec895ea47e993314203154d5d76ef28beb7a7d9a32f52d6522`).

- Provider REA: **Ghidra 12.1.4** (`binary_session` reportou `ghidra`, versão 12.1.4).
- Sessão: `open_binary(path, provider_id="ghidra")` → `analyze_function(procedure="main", detail="complete")` → `close_binary()`.
- Duração total da ponte: **72.844 ms**; `analyze_function` 64.457 ms; `close_ok=true`.
- Evidence ID: `ev_1852c99360e882fa7577461408b572ba559be98e47efc9e0da4ab3cf5e46326c`.
- Endereço canônico: `0x140001760`, assinatura `int main(void)`, corpo 39 bytes.
- **Pseudocódigo C real retornado pelo Ghidra:**
  ```c
  int main(void)
  {
    __main();
    puts("Ultron RE sample v1");
    return 0;
  }
  ```
- `callers`/`callees` e `assembly` também retornados no dossiê.
- Limitações do próprio REA preservadas: fluxos indiretos sem alvo não são representados; classificações Ghidra FunctionManager não resolvem chamadas sem alvo; pseudocódigo não é código-fonte original.

## Correção necessária encontrada

A primeira tentativa falhou com `target_unavailable` porque cada chamada da ponte abria uma **nova sessão stdio REA**, perdendo o binário aberto. A ponte foi refatorada (`adapters/rea_adapter.py::sequence`) para manter **uma única sessão** em `open → analyze → close`. Após a correção, a descompilação foi homologada.

## Integração no MCP

`reverse_decompile_function(path, function="main", engine="ghidra")` agora usa `rea_adapter.decompile` e retorna `pseudocode`, `assembly`, `callers`, `callees`, `evidence_id` e `provider`. Fallback para Rizin `pdc` somente se Ghidra estiver indisponível (declarado no envelope).
