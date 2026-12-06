/**
 * Exposicao controlada do Ultron Reverse Engineering MCP no Ultron Next.
 *
 * Regras: somente leitura no alvo; ponte CLI aplica a mesma allowlist e
 * auditoria do MCP; sem shell; timeout; argumentos filtrados; escopo READ
 * para analises e WRITE apenas para geracao de relatorio.
 */
import { spawn } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { UltraError } from "./core.mjs";
import { READ, WRITE } from "./auth.mjs";

const REPO_ROOT = process.env.ULTRON_RE_REPO ?? path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const PYTHON = process.env.ULTRON_RE_PYTHON ?? "python";
const CLI = process.env.ULTRON_RE_CLI ?? path.join(REPO_ROOT, "reverse_cli.py");
const TIMEOUT_MS = 180_000;
const MAX_OUTPUT = 2 * 1024 * 1024;

const OPTIONAL = {
  authorization: "--authorization",
  path_b: "--path-b",
  function: "--function",
  engine: "--engine",
  format: "--format",
  min_length: "--min-length",
  limit: "--limit",
  encoding: "--encoding",
  rules: "--rules",
};
const FLAGS = { deep: "--deep", decompile: "--decompile" };

const DEFS = {
  reverse_health: { desc: "Saude do Ultron RE: motores, circuitos, auditoria e politica.", scope: READ, schema: {}, optional: ["authorization"] },
  reverse_detect_binary: { desc: "Detecta formato de binario sem executar o alvo.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_analyze_executable: { desc: "Analise estatica de executavel proprio/autorizado.", scope: READ, schema: { path: { type: "string" }, deep: { type: "boolean" } }, required: ["path"], optional: ["deep", "authorization"] },
  reverse_analyze_dll: { desc: "Metadados, imports e exports de biblioteca Windows.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_analyze_apk: { desc: "Analise estrutural autorizada de APK.", scope: READ, schema: { path: { type: "string" }, decompile: { type: "boolean" } }, required: ["path"], optional: ["decompile", "authorization"] },
  reverse_extract_strings: { desc: "Extrai strings ASCII/UTF-16LE com redacao de segredos.", scope: READ, schema: { path: { type: "string" }, min_length: { type: "integer" }, limit: { type: "integer" }, encoding: { type: "string" } }, required: ["path"], optional: ["min_length", "limit", "encoding", "authorization"] },
  reverse_list_imports: { desc: "Lista imports de binario proprio/autorizado.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_list_exports: { desc: "Lista exports de binario proprio/autorizado.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_list_permissions: { desc: "Lista permissoes declaradas em APK autorizado.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_list_functions: { desc: "Lista funcoes detectadas estaticamente.", scope: READ, schema: { path: { type: "string" }, limit: { type: "integer" } }, required: ["path"], optional: ["limit", "authorization"] },
  reverse_decompile_function: { desc: "Descompila funcao/classe com Rizin, JADX ou Ghidra/REA.", scope: READ, schema: { path: { type: "string" }, function: { type: "string" }, engine: { type: "string" } }, required: ["path", "function"], optional: ["engine", "authorization"] },
  reverse_dependency_analysis: { desc: "Mapeia dependencias estaticas de binario.", scope: READ, schema: { path: { type: "string" } }, required: ["path"], optional: ["authorization"] },
  reverse_compare_versions: { desc: "Compara duas versoes de artefato proprio.", scope: READ, schema: { path: { type: "string" }, path_b: { type: "string" } }, required: ["path", "path_b"], optional: ["authorization"] },
  reverse_yara_scan: { desc: "Varre arquivo com regras YARA ou padroes declarados.", scope: READ, schema: { path: { type: "string" }, rules: { type: "string" } }, required: ["path"], optional: ["rules", "authorization"] },
  reverse_generate_report: { desc: "Gera relatorio tecnico no diretorio de relatorios do MCP.", scope: WRITE, schema: { path: { type: "string" }, format: { type: "string" } }, required: ["path"], optional: ["format", "authorization"] },
};

export const REVERSE_SCOPES = Object.freeze(
  Object.fromEntries(Object.entries(DEFS).map(([name, def]) => [name, def.scope])),
);

function buildArgs(name, args = {}) {
  const def = DEFS[name];
  const argv = [CLI, "--tool", name];
  for (const key of def.required ?? []) {
    const value = args[key];
    if (typeof value !== "string" || !value.trim()) throw new UltraError("RE_MISSING_ARG", key);
    argv.push(OPTIONAL[key] ?? `--${key.replace(/_/g, "-")}`, value);
  }
  for (const key of def.optional ?? []) {
    if (!(key in args) || args[key] === undefined || args[key] === null || args[key] === "") continue;
    if (FLAGS[key]) {
      argv.push(FLAGS[key]);
      continue;
    }
    const flag = OPTIONAL[key];
    if (!flag) continue;
    const value = String(args[key]);
    if (value.length > 64 * 1024) throw new UltraError("RE_ARG_TOO_LARGE", key);
    argv.push(flag, value);
  }
  return argv;
}

async function invoke(name, args, context) {
  const argv = buildArgs(name, args ?? {});
  const identity = context?.identity ?? null;
  return await new Promise((resolve, reject) => {
    const child = spawn(PYTHON, argv, {
      windowsHide: true,
      shell: false,
      stdio: ["ignore", "pipe", "pipe"],
      // Ambiente controlado: o supervisor SYSTEM pode injetar PYTHON* que
      // quebra a resolucao de site-packages no filho Python.
      env: {
        SystemRoot: process.env.SystemRoot ?? "C:\\Windows",
        PATH: process.env.PATH ?? "C:\\Windows\\system32;C:\\Windows",
        TEMP: process.env.TEMP ?? os.tmpdir(),
        TMP: process.env.TMP ?? os.tmpdir(),
        COMSPEC: process.env.COMSPEC ?? "C:\\Windows\\system32\\cmd.exe",
        USERPROFILE: process.env.USERPROFILE ?? os.homedir(),
        APPDATA: process.env.APPDATA ?? path.join(os.homedir(), "AppData", "Roaming"),
        LOCALAPPDATA: process.env.LOCALAPPDATA ?? path.join(os.homedir(), "AppData", "Local"),
        PYTHONIOENCODING: "utf-8",
        PYTHONPATH: process.env.ULTRON_RE_PYTHONPATH ?? path.join(REPO_ROOT, "src"),
      },
    });
    let out = "";
    let err = "";
    let done = false;
    const timer = setTimeout(() => {
      if (done) return;
      done = true;
      child.kill();
      reject(new UltraError("RE_BRIDGE_TIMEOUT", `${name}:${TIMEOUT_MS}ms`));
    }, TIMEOUT_MS);
    child.stdout.on("data", (chunk) => {
      out = (out + chunk.toString("utf8")).slice(0, MAX_OUTPUT);
    });
    child.stderr.on("data", (chunk) => {
      err = (err + chunk.toString("utf8")).slice(-8 * 1024);
    });
    child.on("error", (error) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      reject(new UltraError("RE_BRIDGE_FAILED", error.message));
    });
    child.on("close", () => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      let payload;
      try {
        payload = JSON.parse(out);
      } catch {
        reject(new UltraError("RE_BRIDGE_BAD_JSON", `${name}:${err.slice(-240)}`));
        return;
      }
      if (payload?.ok !== true) {
        resolve({ ok: false, tool: name, identity, error: payload?.error ?? "RE_CALL_FAILED", detail: payload });
        return;
      }
      resolve({ ...payload, identity, via: "ultron-next->ultron-reverse-cli" });
    });
  });
}

export function reverseToolSpecs(spec) {
  return Object.entries(DEFS).map(([name, def]) =>
    spec(
      name,
      def.desc,
      { type: "object", properties: def.schema, required: def.required ?? [], additionalProperties: false },
      (args, context) => invoke(name, args, context),
      { readOnlyHint: def.scope === READ, idempotentHint: def.scope === READ, openWorldHint: false },
    ),
  );
}
