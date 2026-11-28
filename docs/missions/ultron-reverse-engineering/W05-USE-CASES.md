# W05 — Casos de uso AFRANTECH homologados

| # | Caso de uso | Ferramentas | Evidência |
|---|---|---|---|
| 1 | Diagnóstico de executáveis Windows | `reverse_analyze_executable`, `reverse_detect_binary` | `hello_v1.exe` detectado PE32+, 82 funções, 46 imports |
| 2 | Investigação de falhas em DLLs | `reverse_analyze_dll`, `reverse_list_imports`, `reverse_list_exports` | PE parser nativo: 46 imports, tabela de exports vazia corretamente reportada |
| 3 | Análise de dependências | `reverse_dependency_analysis` | 9 bibliotecas vinculadas listadas em `hello_v1.exe` |
| 4 | Auditoria de segurança do Ultron | `reverse_extract_strings`, `reverse_yara_scan`, `reverse_generate_report` | strings extraídas com redação; regra YARA sem motor reporta `UNAVAILABLE` (sem falso positivo) |
| 5 | Diagnóstico de incompatibilidades | `reverse_detect_binary`, `reverse_analyze_executable` | metadados PE (machine, subsystem, DLL characteristics) |
| 6 | Comparação entre versões | `reverse_compare_versions` | `hello_v1.exe` vs `hello_v2.exe`: diff de imports/exports/contagem de funções |
| 7 | Análise estrutural autorizada de Android | `reverse_analyze_apk`, `reverse_list_permissions`, `reverse_decompile_function` | APK próprio `FalaZe_Monitor_TAG03_v1.0.apk`: manifest via APKTool, permissões, componentes |
| 8 | Investigação de falhas em instaladores | `reverse_extract_strings`, `reverse_dependency_analysis` | aplicável a MSI/EXE (detecção PE + dependências) |
| 9 | Recuperação de informações de componentes próprios sem código-fonte | `reverse_decompile_function` (JADX/Rizin), `reverse_generate_report` | JADX para DEX/Java; Rizin `pdc` para nativo; relatório gravado em `reports/` |

## Limitações por caso

- Caso 4: YARA nativo ausente;varredura com regras YARA **não é executada** e é declarada como tal. Fallback regex disponível apenas para padrões explícitos.
- Caso 9: pseudocódigo Rizin não é descompilação C completa; `engine: "ghidra"` usa a ponte REA quando disponível.
- Caso 7: permissões declaradas não implicam concessão em runtime.
