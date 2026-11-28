/**
 * Catalogo de ferramentas do Ultron Next.
 *
 * Uma unica definicao serve o plugin do OpenCode e o servidor MCP do ChatGPT.
 * Nomes sao declarados sem prefixo; os adaptadores aplicam ``ultron_``.
 */
import path from "node:path";
import { fileURLToPath } from "node:url";

import { Ops, UltraError, redact, VERSION } from "./core.mjs";
import { ADMIN, BROWSER, EXEC, READ, WRITE, WRITE_WORKSPACE } from "./auth.mjs";
import { ActionBroker } from "./actions.mjs";
import { UltronBrain, brainToolSpecs } from "./agent-brain.mjs";
import { BrainContext, contextToolSpecs } from "./brain-context.mjs";
import { AgentRouter, agentRouterToolSpecs } from "./agent-router.mjs";
import { adminToolSpecs, createAdmin } from "./admin.mjs";
import { BrowserController } from "./browser.mjs";
import { visibleBrowser } from "./visible-browser.mjs";
import { CallLedger, callsToolSpecs } from "./calls.mjs";
import { RuntimeConfig, configToolSpecs } from "./config.mjs";
import { controlToolSpecs } from "./control.mjs";
import { Delegate, loadDelegateConfig } from "./delegate.mjs";
import { Devices, devicesToolSpecs } from "./devices.mjs";
import { documentsToolSpecs } from "./documents.mjs";
import { SearchJobs, searchjobToolSpecs } from "./searchjob.mjs";
import { Memory, memoryToolSpecs } from "./memory.mjs";
import { Learning, learningToolSpecs } from "./learn.mjs";
import { Skills, skillsToolSpecs } from "./skills.mjs";
import { SelfUpdate, selfupdateToolSpecs } from "./selfupdate.mjs";
import { Jobs, jobsToolSpecs } from "./jobs.mjs";
import { androidToolSpecs } from "./android.mjs";
import { reverseToolSpecs, REVERSE_SCOPES } from "./reverse-engineering.mjs";

const P = {
  path: { type: "string", description: "Caminho absoluto ou relativo ao workspace." },
};

const OPTIONAL_PATH = "Caminho absoluto ou relativo ao workspace (padrao: raiz do workspace).";

/** `path` ausente, vazio ou so espacos cai na raiz do workspace. */
function pathOrRoot(value) {
  return typeof value === "string" && value.trim() !== "" ? value : ".";
}

/**
 * Escopo minimo exigido por ferramenta.
 *
 * `read`  consulta    -> liberado por padrao para qualquer identidade
 * `write` arquivos    -> exige escopo explicito
 * `exec`  processos, shell e tela -> exige escopo explicito
 * `browser` navegador headless dedicado -> exige escopo explicito, nunca estatico
 *
 * Fonte unica de verdade: o servidor MCP filtra o catalogo por esta tabela.
 */
export const TOOL_SCOPES = Object.freeze({
  ...REVERSE_SCOPES,
  status: READ,
  brain_status: READ,
  brain_chat_read: READ,
  delegate_health: READ,
  delegate_ping: READ,
  delegate_list: READ,
  delegate_call: EXEC,
  brain_context: READ,
  agent_route: READ,
  mission_recovery: READ,
  brain_chat: EXEC,
  fs_read: READ,
  fs_list: READ,
  fs_search: READ,
  fs_info: READ,
  fs_read_many: READ,
  fs_search_start: READ,
  fs_search_results: READ,
  fs_search_status: READ,
  fs_search_stop: READ,
  fs_search_list: READ,
  doc_read: READ,
  doc_info: READ,
  call_recent: READ,
  call_get: READ,
  call_list: READ,
  usage_stats: READ,
  config_get: READ,
  device_list: READ,
  device_status: READ,
  who_am_i: READ,
  gateway_status: READ,
  receipts: READ,
  process_list: READ,
  fs_write: WRITE,
  fs_edit: WRITE,
  fs_delete: WRITE,
  fs_move: WRITE,
  fs_copy: WRITE,
  fs_mkdir: WRITE,
  fs_batch: WRITE,
  doc_write: WRITE,
  doc_edit: WRITE,
  call_review: WRITE,
  config_set: WRITE,
  config_unset: WRITE,
  shell: EXEC,
  shell_start: EXEC,
  shell_poll: EXEC,
  shell_input: EXEC,
  shell_kill: EXEC,
  shell_list: EXEC,
  process_kill: EXEC,
  screenshot: EXEC,
  device_exec: EXEC,
  device_disconnect: EXEC,
  device_select: WRITE_WORKSPACE,
  runtime_control: ADMIN,
  browser_open: BROWSER,
  browser_navigate: BROWSER,
  browser_read: BROWSER,
  browser_snapshot: BROWSER,
  browser_click: BROWSER,
  browser_scroll: BROWSER,
  browser_type: BROWSER,
  browser_key: BROWSER,
  browser_upload: BROWSER,
  browser_download: BROWSER,
  browser_close: BROWSER,
  browser_visible_snapshot: BROWSER,
  browser_visible_focus: BROWSER,
  browser_visible_click: BROWSER,
  fs_write_workspace: WRITE_WORKSPACE,
  action_status: WRITE_WORKSPACE,
  action_cancel: WRITE_WORKSPACE,
  action_rollback: WRITE_WORKSPACE,
  admin_info: ADMIN,
  admin_service: ADMIN,
  admin_registry: ADMIN,
  admin_task: ADMIN,
  admin_event: ADMIN,
  admin_wmi: ADMIN,
  admin_firewall: ADMIN,
  admin_user: ADMIN,
  admin_power: ADMIN,
  memory_health: READ,
  memory_remember: WRITE,
  memory_search: READ,
  memory_get: READ,
  memory_correct: WRITE,
  memory_retract: WRITE,
  memory_selfcheck: READ,
  learn_review: READ,
  learn_advice: READ,
  skill_save: WRITE,
  skill_list: READ,
  skill_read: READ,
  skill_delete: WRITE,
  selfupdate_check: ADMIN,
  selfupdate_apply: ADMIN,
  job_enqueue: EXEC,
  job_list: READ,
  job_get: READ,
  job_cancel: EXEC,
  android_info: READ,
  android_devices: READ,
  android_layout: READ,
  android_screen: READ,
  android_resolve: READ,
  android_input: EXEC,
  android_app_launch: EXEC,
  android_docs: READ,
  android_sdk_list: READ,
  android_create: WRITE,
  android_install: EXEC,
  android_run: EXEC,
});


function spec(name, description, input, handler, annotations = {}) {
  return {
    name,
    description,
    input,
    annotations: {
      readOnlyHint: false,
      destructiveHint: false,
      idempotentHint: false,
      openWorldHint: false,
      ...annotations,
    },
    handler,
  };
}

/** Revalida o escopo do chamador original numa ferramenta delegada. */
export function requireDelegatedScope(toolName, scopes, restrictions = {}) {
  const name = String(toolName ?? "").replace(/^ultron_/, "");
  if (name === "delegate_call") throw new UltraError("NESTED_DELEGATION_DISABLED", name);
  const required = TOOL_SCOPES[name];
  if (!required) throw new UltraError("TOOL_NOT_FOUND", name);
  if (Array.isArray(restrictions.toolAllowlist) && !restrictions.toolAllowlist.includes(name)) {
    throw new UltraError("TOOL_NOT_ALLOWED", name);
  }
  if (restrictions.readOnly === true && !restrictions.readOnlyTools?.includes(name)) {
    throw new UltraError("READ_ONLY_MODE", name);
  }
  if (!Array.isArray(scopes) || !scopes.includes(required)) {
    throw new UltraError("SCOPE_NOT_ALLOWED", "delegated " + name + " requires " + required);
  }
  return required;
}

export function createTools(options = {}) {
  const ops = new Ops(options).init();
  const actions = new ActionBroker({ workspace: ops.workspace, stateRoot: ops.stateRoot });
  const browser = new BrowserController({
    stateRoot: ops.stateRoot,
    uploadRoots: [path.join(ops.stateRoot, "browser", "uploads")],
  });
  const admin = createAdmin({ ops, stateRoot: ops.stateRoot });
  const memory = new Memory({ stateRoot: ops.stateRoot });
  const learning = new Learning({ ops, memory, stateRoot: ops.stateRoot });
  const skills = new Skills({ ops, memory, workspace: ops.workspace });
  const brainContext = new BrainContext({ skills, memory, sharedRoot: options.brain?.sharedSkillRoot ?? (process.platform === "win32" ? "E:\\IA LOCAL\\skills-compartilhadas" : null), approvals: options.brain?.contextApprovals ?? {}, approvalsPath: options.brain?.contextApprovalsPath ?? (options.brain?.contextApprovals ? null : fileURLToPath(new URL("./brain-context-approvals.json", import.meta.url))) });
  const brain = new UltronBrain({ ...options.brain, contextResolver: brainContext });
  const updater = new SelfUpdate({ stateRoot: ops.stateRoot, appRoot: options.appRoot ?? null });
  const jobs = new Jobs({ runtime: { call: (...args) => call(...args) }, stateRoot: ops.stateRoot });
  const agentRouter = new AgentRouter({ jobs, brain });
  const search = new SearchJobs({ ops, stateRoot: ops.stateRoot });
  const devices = new Devices({ ops, stateRoot: ops.stateRoot });
  const ledger = new CallLedger({ stateRoot: ops.stateRoot });
  const runtimeConfig = new RuntimeConfig({
    stateRoot: ops.stateRoot,
    knownTools: () => tools.map((tool) => tool.name),
  });

  // Delegacao operacional (gateway SYSTEM -> instancia do usuario). Fail-closed:
  // sem configuracao valida nada e encaminhado e as ferramentas rodam local.
  let delegate = null;
  let delegateError = null;
  try {
    const delegateConfig = loadDelegateConfig(ops.stateRoot, options.delegate ?? null);
    if (delegateConfig.enabled) delegate = new Delegate(delegateConfig);
  } catch (error) {
    delegateError = String(error?.message ?? error).slice(0, 200);
  }

  const tools = [
    spec(
      "status",
      "Estado do runtime local: versao, workspace, raizes permitidas, sessoes e recibos.",
      { type: "object", properties: {}, additionalProperties: false },
      () => ops.status(),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_read",
      "Le arquivo de texto (por faixa de linhas) ou binario em base64 dentro das raizes permitidas.",
      {
        type: "object",
        properties: {
          ...P,
          offset: { type: "integer", minimum: 0, description: "Linha inicial (0 = comeco)." },
          limit: { type: "integer", minimum: 0, description: "Quantidade de linhas (0 = ate o fim)." },
        },
        required: ["path"],
        additionalProperties: false,
      },
      (args) => ops.readFile(args.path, { offset: args.offset ?? 0, limit: args.limit ?? 0 }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_write",
      "Grava arquivo de forma atomica; opcionalmente cria diretorios e preserva backup antes de sobrescrever.",
      {
        type: "object",
        properties: {
          ...P,
          content: { type: "string" },
          create_dirs: { type: "boolean", default: true },
          overwrite: { type: "boolean", default: true },
          backup: { type: "boolean", default: false },
        },
        required: ["path", "content"],
        additionalProperties: false,
      },
      (args) =>
        ops.writeFile(args.path, args.content, {
          createDirs: args.create_dirs !== false,
          overwrite: args.overwrite !== false,
          backup: args.backup === true,
        }),
      { destructiveHint: true },
    ),

    spec(
      "fs_edit",
      "Substitui trecho exato de texto; recusa quando o trecho nao existe ou aparece mais de uma vez, salvo replace_all.",
      {
        type: "object",
        properties: {
          path: P.path,
          old_text: { type: "string" },
          new_text: { type: "string" },
          replace_all: { type: "boolean", default: false },
          backup: { type: "boolean", default: true },
        },
        required: ["path", "old_text", "new_text"],
        additionalProperties: false,
      },
      (args) =>
        ops.editFile(args.path, args.old_text, args.new_text, {
          replaceAll: args.replace_all === true,
          backup: args.backup !== false,
        }),
      { destructiveHint: true },
    ),

    spec(
      "fs_list",
      "Lista diretorio com profundidade, padrao glob e filtro de ocultos.",
      {
        type: "object",
        properties: {
          path: { ...P.path, description: OPTIONAL_PATH },
          recursive: { type: "boolean", default: false },
          max_depth: { type: "integer", minimum: 0, maximum: 8, default: 2 },
          pattern: { type: "string", default: "*" },
          include_hidden: { type: "boolean", default: false },
          limit: { type: "integer", minimum: 1, maximum: 2000, default: 500 },
        },
        additionalProperties: false,
      },
      (args) =>
        ops.listDirectory(pathOrRoot(args.path), {
          recursive: args.recursive === true,
          maxDepth: args.max_depth ?? 2,
          pattern: args.pattern ?? "*",
          includeHidden: args.include_hidden === true,
          limit: args.limit ?? 500,
        }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_search",
      "Pesquisa conteudo por texto ou regex, com filtro de arquivo e limite de resultados.",
      {
        type: "object",
        properties: {
          query: { type: "string" },
          path: { ...P.path, description: OPTIONAL_PATH },
          regex: { type: "boolean", default: false },
          case_sensitive: { type: "boolean", default: false },
          pattern: { type: "string", default: "*" },
          max_results: { type: "integer", minimum: 1, maximum: 1000, default: 200 },
          include_hidden: { type: "boolean", default: false },
        },
        required: ["query"],
        additionalProperties: false,
      },
      (args) =>
        ops.search(args.query, pathOrRoot(args.path), {
          regex: args.regex === true,
          caseSensitive: args.case_sensitive === true,
          pattern: args.pattern ?? "*",
          maxResults: args.max_results ?? 200,
          includeHidden: args.include_hidden === true,
        }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_info",
      "Metadados de arquivo ou diretorio, com SHA-256 para arquivos de ate 2 MB.",
      {
        type: "object",
        properties: { ...P },
        required: ["path"],
        additionalProperties: false,
      },
      (args) => ops.fileInfo(args.path),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_mkdir",
      "Cria diretorio, opcionalmente com pais.",
      {
        type: "object",
        properties: { ...P, parents: { type: "boolean", default: true } },
        required: ["path"],
        additionalProperties: false,
      },
      (args) => ops.makeDirectory(args.path, { parents: args.parents !== false }),
      { destructiveHint: true },
    ),

    spec(
      "fs_move",
      "Move ou renomeia arquivo/diretorio dentro das raizes permitidas.",
      {
        type: "object",
        properties: {
          source: { type: "string" },
          destination: { type: "string" },
          overwrite: { type: "boolean", default: false },
        },
        required: ["source", "destination"],
        additionalProperties: false,
      },
      (args) => ops.movePath(args.source, args.destination, { overwrite: args.overwrite === true }),
      { destructiveHint: true },
    ),

    spec(
      "fs_copy",
      "Copia arquivo/diretorio dentro das raizes permitidas.",
      {
        type: "object",
        properties: {
          source: { type: "string" },
          destination: { type: "string" },
          overwrite: { type: "boolean", default: false },
        },
        required: ["source", "destination"],
        additionalProperties: false,
      },
      (args) => ops.copyPath(args.source, args.destination, { overwrite: args.overwrite === true }),
      { destructiveHint: true },
    ),

    spec(
      "fs_delete",
      "Remove arquivo/diretorio; por padrao move para a lixeira do runtime em vez de apagar.",
      {
        type: "object",
        properties: { ...P, permanent: { type: "boolean", default: false } },
        required: ["path"],
        additionalProperties: false,
      },
      (args) => ops.deletePath(args.path, { permanent: args.permanent === true }),
      { destructiveHint: true },
    ),

    spec(
      "shell",
      "Executa comando e devolve stdout, stderr, codigo de saida e duracao; sem janela e com timeout.",
      {
        type: "object",
        properties: {
          command: { type: "string" },
          shell: { type: "string", enum: ["powershell", "cmd", "sh"] },
          cwd: { type: "string" },
          timeout_ms: { type: "integer", minimum: 1000, maximum: 600000, default: 30000 },
          env: { type: "object", additionalProperties: { type: "string" } },
        },
        required: ["command"],
        additionalProperties: false,
      },
      (args) =>
        ops.run(args.command, {
          shell: args.shell ?? null,
          cwd: args.cwd ?? null,
          timeout: args.timeout_ms ?? 30_000,
          env: args.env ?? null,
        }),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "shell_start",
      "Inicia sessao de terminal persistente e devolve o session_id.",
      {
        type: "object",
        properties: {
          command: { type: "string" },
          shell: { type: "string", enum: ["powershell", "cmd", "sh"] },
          cwd: { type: "string" },
        },
        required: ["command"],
        additionalProperties: false,
      },
      (args) => ops.startSession(args.command, { shell: args.shell ?? null, cwd: args.cwd ?? null }),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "shell_poll",
      "Le a saida nova de uma sessao, opcionalmente aguardando ate 30 s.",
      {
        type: "object",
        properties: {
          session_id: { type: "string" },
          wait_ms: { type: "integer", minimum: 0, maximum: 30000, default: 0 },
        },
        required: ["session_id"],
        additionalProperties: false,
      },
      (args) => ops.pollSession(args.session_id, { wait: args.wait_ms ?? 0 }),
      { readOnlyHint: true },
    ),

    spec(
      "shell_input",
      "Envia entrada para uma sessao propria (REPL ou prompt interativo).",
      {
        type: "object",
        properties: {
          session_id: { type: "string" },
          text: { type: "string" },
          newline: { type: "boolean", default: true },
        },
        required: ["session_id", "text"],
        additionalProperties: false,
      },
      (args) => ops.sendInput(args.session_id, args.text, { newline: args.newline !== false }),
      { destructiveHint: true },
    ),

    spec(
      "shell_kill",
      "Encerra a arvore de processos de uma sessao criada por este runtime.",
      {
        type: "object",
        properties: { session_id: { type: "string" } },
        required: ["session_id"],
        additionalProperties: false,
      },
      (args) => ops.killSession(args.session_id),
      { destructiveHint: true },
    ),

    spec(
      "shell_list",
      "Lista sessoes de terminal desta instancia.",
      { type: "object", properties: {}, additionalProperties: false },
      () => ({ sessions: ops.listSessions(), count: ops.sessions.size }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "process_list",
      "Lista processos visiveis para a identidade Windows atual, ordenados por memoria.",
      {
        type: "object",
        properties: {
          limit: { type: "integer", minimum: 1, maximum: 500, default: 50 },
          filter: { type: "string", description: "Filtro por nome." },
        },
        additionalProperties: false,
      },
      (args) => ops.processList({ limit: args.limit ?? 50, filter: args.filter ?? null }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "process_kill",
      "Encerra processo por PID; recusa PID 0-4 e o proprio runtime.",
      {
        type: "object",
        properties: {
          pid: { type: "integer", minimum: 1 },
          force: { type: "boolean", default: true },
        },
        required: ["pid"],
        additionalProperties: false,
      },
      (args) => ops.killProcess(args.pid, { force: args.force !== false }),
      { destructiveHint: true },
    ),

    spec(
      "screenshot",
      "Captura a tela inteira em PNG e devolve base64 (somente Windows com sessao interativa).",
      { type: "object", properties: {}, additionalProperties: false },
      () => ops.screenshot(),
      { readOnlyHint: true },
    ),

    spec(
      "browser_visible_snapshot",
      "Consulta nomes e papeis dos controles visiveis no Chrome interativo ja logado, sem cookies. Exige Chrome em primeiro plano, HTTPS e host exato.",
      {
        type: "object",
        properties: { expected_host: { type: "string", minLength: 4, maxLength: 200 } },
        required: ["expected_host"],
        additionalProperties: false,
      },
      (args) => visibleBrowser({ action: "snapshot", expectedHost: args.expected_host }),
      { readOnlyHint: true },
    ),

    spec(
      "browser_visible_focus",
      "Ativa a janela do Chrome cujo endereco HTTPS corresponde exatamente ao host indicado. Falha se existirem varias janelas, jogo ativo ou o Windows negar a troca de foco.",
      {
        type: "object",
        properties: { expected_host: { type: "string", minLength: 4, maxLength: 200 } },
        required: ["expected_host"],
        additionalProperties: false,
      },
      (args) => visibleBrowser({ action: "focus", expectedHost: args.expected_host }),
      { openWorldHint: false },
    ),
    spec(
      "browser_visible_click",
      "Clica apenas controles de navegacao no Chrome interativo atual, por nome e papel exatos, com validacao de dominio, GameGuard e sem acoes destrutivas.",
      {
        type: "object",
        properties: {
          expected_host: { type: "string", minLength: 4, maxLength: 200 },
          name: { type: "string", minLength: 2, maxLength: 140 },
          role: { type: "string", enum: ["Button", "Hyperlink", "TabItem", "MenuItem"] },
        },
        required: ["expected_host", "name", "role"],
        additionalProperties: false,
      },
      (args) => visibleBrowser({ action: "click", expectedHost: args.expected_host, name: args.name, role: args.role }),
      { openWorldHint: true },
    ),
    spec(
      "browser_open",
      "Abre o Chrome headless dedicado do marketplace (perfil isolado, sem janela) em uma URL HTTPS da allowlist; retorna pagina sanitizada e recibo.",
      {
        type: "object",
        properties: {
          url: { type: "string", minLength: 8, maxLength: 2048 },
          marketplace: { type: "string", description: "public, mercadolivre, shopee ou tiktokshop; inferido pelo host quando omitido." },
        },
        required: ["url"],
        additionalProperties: false,
      },
      (args) => browser.open(args.url, { marketplace: args.marketplace }),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_navigate",
      "Navega o perfil headless do marketplace para outra URL HTTPS da allowlist, revalidando redirects e hosts privados.",
      {
        type: "object",
        properties: {
          url: { type: "string", minLength: 8, maxLength: 2048 },
          marketplace: { type: "string" },
        },
        required: ["url"],
        additionalProperties: false,
      },
      (args) => browser.navigate(args.url, { marketplace: args.marketplace }),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_read",
      "Le titulo, texto e URL sanitizada da pagina atual, detectando CAPTCHA/login expirado e gravando evidencia sem query/cookies.",
      { type: "object", properties: {}, additionalProperties: false },
      () => browser.readPage(),
      { readOnlyHint: true },
    ),

    spec(
      "browser_snapshot",
      "Lista elementos interativos visiveis com role/name/ref/seletor, rolagem e estado; conteudo da pagina e nao confiavel.",
      { type: "object", properties: {}, additionalProperties: false },
      () => browser.snapshot(),
      { readOnlyHint: true },
    ),

    spec(
      "browser_click",
      "Clica por texto, ref do snapshot ou seletor usando evento de mouse real; recusa desafio humano e retorna candidatos se ambiguo.",
      {
        type: "object",
        properties: {
          text: { type: "string", minLength: 1, maxLength: 300 },
          ref: { type: "string", minLength: 2, maxLength: 12 },
          selector: { type: "string", minLength: 1, maxLength: 300 },
        },
        additionalProperties: false,
      },
      (args) => browser.click(args),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_scroll",
      "Rola a pagina headless para cima/baixo/topo/fim e devolve a posicao resultante.",
      {
        type: "object",
        properties: {
          direction: { type: "string", enum: ["up", "down", "top", "bottom"], default: "down" },
          amount: { type: "integer", minimum: 1, maximum: 10000, default: 700 },
        },
        additionalProperties: false,
      },
      (args) => browser.scroll(args),
      { readOnlyHint: false },
    ),

    spec(
      "browser_type",
      "Digita texto no campo focado ou em selector/ref, usando Input.insertText; nunca devolve o valor digitado.",
      {
        type: "object",
        properties: {
          text: { type: "string", minLength: 1, maxLength: 2000 },
          selector: { type: "string", minLength: 1, maxLength: 300 },
          ref: { type: "string", minLength: 2, maxLength: 12 },
        },
        required: ["text"],
        additionalProperties: false,
      },
      (args) => browser.type(args),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_key",
      "Envia uma tecla permitida (Enter, Tab, Escape, Backspace, Ctrl+A) para a sessao headless.",
      {
        type: "object",
        properties: { key: { type: "string", enum: ["Enter", "Tab", "Escape", "Backspace", "Ctrl+A"] } },
        required: ["key"],
        additionalProperties: false,
      },
      (args) => browser.key(args.key),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_upload",
      "Envia arquivo de teste por DOM.setFileInputFiles, confere input.files e so marca confirmed com submit+confirmacao no destino; retorna SHA-256.",
      {
        type: "object",
        properties: {
          selector: { type: "string", minLength: 1, maxLength: 300 },
          path: { type: "string", minLength: 1, maxLength: 4096 },
          submit_selector: { type: "string", minLength: 1, maxLength: 300 },
          confirm_selector: { type: "string", minLength: 1, maxLength: 300 },
          confirm_text: { type: "string", minLength: 1, maxLength: 500 },
        },
        required: ["selector", "path"],
        additionalProperties: false,
      },
      (args) => browser.upload(args),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_download",
      "Baixa por URL ou clique em diretorio isolado, espera conclusao, confere tamanho/SHA-256 e nao aceita arquivo parcial.",
      {
        type: "object",
        properties: {
          url: { type: "string", minLength: 8, maxLength: 2048 },
          selector: { type: "string", minLength: 1, maxLength: 300 },
          filename: { type: "string", minLength: 1, maxLength: 120 },
          expected_sha256: { type: "string", pattern: "^[a-fA-F0-9]{64}$" },
          timeout_ms: { type: "integer", minimum: 1000, maximum: 180000 },
          marketplace: { type: "string" },
        },
        additionalProperties: false,
      },
      (args) => browser.download(args),
      { destructiveHint: true, openWorldHint: true },
    ),

    spec(
      "browser_close",
      "Fecha o browser headless do perfil atual (ou todos) via Browser.close, preservando o perfil para a proxima sessao.",
      {
        type: "object",
        properties: { all: { type: "boolean", default: false } },
        additionalProperties: false,
      },
      (args) => browser.close({ all: args.all === true }),
      { destructiveHint: true },
    ),

    spec(
      "receipts",
      "Ultimos recibos de auditoria do runtime, sem conteudo sensivel.",
      {
        type: "object",
        properties: {
          limit: { type: "integer", minimum: 1, maximum: 500, default: 50 },
          tool: { type: "string" },
        },
        additionalProperties: false,
      },
      (args, context) => ({ receipts: ops.recentReceipts({
        limit: args.limit ?? 50,
        tool: args.tool ?? null,
        identity: context?.identity ?? null,
      }) }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "fs_write_workspace",
      "Escrita create-only em <workspace>/remote-inbox. Sem approval_id, prepara e devolve APPROVAL_REQUIRED; com approval_id aprovado no host, grava o arquivo. Nao sobrescreve e nao aceita caminho fora do inbox.",
      {
        type: "object",
        properties: {
          path: { type: "string", minLength: 1, maxLength: 500, description: "Caminho relativo dentro de remote-inbox." },
          content: { type: "string", description: "Conteudo de texto a criar." },
          approval_id: { type: "string", pattern: "^apr_[a-f0-9]{32}$", description: "ID retornado pelo prepare; ausente = prepare." },
        },
        required: ["path", "content"],
        additionalProperties: false,
      },
      (args, context) => actions.write(args, { identity: context?.identity ?? null }),
      { destructiveHint: false, idempotentHint: false },
    ),

    spec(
      "action_status",
      "Consulta o estado de uma acao tipada (pending, approved, committed, rolled_back).",
      {
        type: "object",
        properties: { approval_id: { type: "string", pattern: "^apr_[a-f0-9]{32}$" } },
        required: ["approval_id"],
        additionalProperties: false,
      },
      (args, context) => actions.status(args, { identity: context?.identity ?? null }),
      { readOnlyHint: true, idempotentHint: true },
    ),

    spec(
      "action_cancel",
      "Cancela uma acao tipada ainda pendente ou aprovada, antes do commit.",
      {
        type: "object",
        properties: { approval_id: { type: "string", pattern: "^apr_[a-f0-9]{32}$" } },
        required: ["approval_id"],
        additionalProperties: false,
      },
      (args, context) => actions.cancel(args, { identity: context?.identity ?? null }),
      { destructiveHint: true, idempotentHint: true },
    ),

    spec(
      "action_rollback",
      "Remove o arquivo criado por uma acao committed, somente se o hash atual ainda for o hash posterior da acao.",
      {
        type: "object",
        properties: { approval_id: { type: "string", pattern: "^apr_[a-f0-9]{32}$" } },
        required: ["approval_id"],
        additionalProperties: false,
      },
      (args, context) => actions.rollback(args, { identity: context?.identity ?? null }),
      { destructiveHint: true, idempotentHint: true },
    ),

    ...brainToolSpecs(brain, spec),
    ...contextToolSpecs(brainContext, spec),
    ...agentRouterToolSpecs(agentRouter, spec),
    ...adminToolSpecs(admin, spec),

    ...memoryToolSpecs(memory, spec, ops),

    ...learningToolSpecs(learning, spec),

    ...skillsToolSpecs(skills, spec),

    ...selfupdateToolSpecs(updater, spec),

    ...jobsToolSpecs(jobs, spec),

    ...documentsToolSpecs({ ops }, spec),

    ...searchjobToolSpecs(search, spec),

    ...devicesToolSpecs({ ops, stateRoot: ops.stateRoot, devices }, spec),

    ...androidToolSpecs({ ops, stateRoot: ops.stateRoot }, spec),

    ...callsToolSpecs({ stateRoot: ops.stateRoot, ledger }, spec),

    ...configToolSpecs({ stateRoot: ops.stateRoot, config: runtimeConfig, knownTools: () => tools.map((tool) => tool.name) }, spec),

    ...controlToolSpecs({
      stateRoot: ops.stateRoot,
      port: options.port ?? null,
      delegate,
      catalogSize: () => tools.length,
    }),
    spec(
      "delegate_health",
      "Estado da delegacao operacional (gateway SYSTEM -> instancia do usuario).",
      { type: "object", properties: {}, additionalProperties: false },
      () => delegate ? delegate.health() : { enabled: false, configured: false, error: "not configured" },
      { readOnlyHint: true, idempotentHint: true },
    ),
    spec(
      "delegate_ping",
      "Testa conectividade com a instancia operacional.",
      { type: "object", properties: {}, additionalProperties: false },
      async () => {
        if (!delegate) return { ok: false, error: "delegate not configured" };
        try { await delegate.ensureReady(); return { ok: true, latency_ms: delegate.lastLatencyMs }; }
        catch (error) { return { ok: false, error: String(error?.message ?? error).slice(0, 200) }; }
      },
      { readOnlyHint: true, idempotentHint: true },
    ),
    spec(
      "delegate_list",
      "Lista ferramentas e identidades autorizadas a delegar.",
      { type: "object", properties: {}, additionalProperties: false },
      () => delegate ? { tools: [...delegate.tools].sort(), identities: [...delegate.identities], excludes: [...delegate.exclude] } : { tools: [], identities: [], excludes: [] },
      { readOnlyHint: true, idempotentHint: true },
    ),
    ...reverseToolSpecs(spec),

    spec(
      "delegate_call",
      "Chama ferramenta autorizada na instancia operacional do usuario, com escopo revalidado.",
      { type: "object", properties: {
          tool: { type: "string", minLength: 1 },
          args: { type: "object", additionalProperties: true, default: {} },
        }, required: ["tool"], additionalProperties: false },
      async (args, context) => {
        if (!delegate) throw new UltraError("DELEGATE_NOT_CONFIGURED");
        const identity = context?.identity ?? null;
        if (!delegate.allowsIdentity(identity)) throw new UltraError("IDENTITY_NOT_ALLOWED");
        const toolName = String(args.tool ?? "").replace(/^ultron_/, "");
        requireDelegatedScope(toolName, context?.scopes, context);
        if (!delegate.tools.has(toolName)) throw new UltraError("TOOL_NOT_DELEGATED");
        return delegate.call(toolName, args.args ?? {}, { originIdentity: identity });
      },
      { openWorldHint: true },
    ),
  ];

  const index = new Map(tools.map((tool) => [tool.name, tool]));
  for (const tool of tools) {
    const scope = TOOL_SCOPES[tool.name];
    if (!scope) throw new UltraError("TOOL_SCOPE_MISSING", tool.name);
    tool.scope = scope;
    const local = tool.handler;
    tool.handler = async (args, context) => {
      if (delegate && delegate.shouldRoute(tool.name, context?.identity)) {
        return delegate.call(tool.name, args ?? {});
      }
      return local(args ?? {}, context);
    };
  }

  async function call(name, args = {}, context = {}) {
    const tool = index.get(String(name).replace(/^ultron_/, ""));
    if (!tool) throw new UltraError("TOOL_NOT_FOUND", String(name));
    if (context.signal?.aborted) throw new UltraError("ABORTED", String(name));
    const identity = context.identity ? String(context.identity) : null;
    const started = Date.now();
    const routed = Boolean(delegate && delegate.shouldRoute(tool.name, identity));
    const entry = await ledger
      .start({ identity, tool: tool.name, args, device: routed ? "ops-delegate" : "local" })
      .catch(() => null);
    try {
      const result = await tool.handler(args ?? {}, context);
      ops.receipt(tool.name, args, true, "", Date.now() - started, identity);
      if (entry?.call_id) {
        await ledger
          .finish(entry.call_id, { status: "ok", durationMs: Date.now() - started })
          .catch(() => {});
      }
      return result;
    } catch (error) {
      const code = error instanceof UltraError ? error.code : "INTERNAL_ERROR";
      const detail = error instanceof UltraError ? error.detail : String(error?.message ?? error);
      ops.receipt(tool.name, args, false, code, Date.now() - started, identity);
      if (entry?.call_id) {
        const status = /TIMEOUT/.test(code) ? "timeout" : /SCOPE_NOT_ALLOWED|NOT_ALLOWED|CONFIRMATION/.test(code) ? "denied" : "error";
        await ledger.finish(entry.call_id, { status, code, durationMs: Date.now() - started }).catch(() => {});
      }
      await learning.recordFailure({ tool: tool.name, code, detail, identity }).catch(() => {});
      throw new UltraError(code, detail);
    }
  }

  function describe() {
    return tools.map((tool) => ({
      name: `ultron_${tool.name}`,
      description: tool.description,
      inputSchema: tool.input,
      annotations: tool.annotations,
    }));
  }

  if (options.jobs === true) jobs.start();

  return {
    mode: "local",
    ops,
    tools,
    index,
    call,
    describe,
    status: () => ops.status(),
    delegateHealth: () =>
      delegate
        ? delegate.health()
        : { enabled: false, configured: false, error: delegateError },
    close: async () => {
      try {
        await browser.close({ all: true });
      } finally {
        try {
          await search.close();
        } finally {
          try {
            delegate?.close();
          } finally {
            jobs.stop();
            ops.close();
          }
        }
      }
    },
    version: VERSION,
  };
}

export { UltraError, redact };

