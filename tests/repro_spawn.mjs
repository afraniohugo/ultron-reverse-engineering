import { spawn } from "node:child_process";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PYTHON = process.env.ULTRON_RE_PYTHON ?? "python";
const CLI = path.join(ROOT, "reverse_cli.py");
const target = path.join(ROOT, "samples", "hello_v2.exe");
const env = {
  ...process.env,
  PYTHONIOENCODING: "utf-8",
  USERPROFILE: process.env.USERPROFILE ?? os.homedir(),
  PYTHONPATH: path.join(ROOT, "src"),
};
const child = spawn(PYTHON, [CLI, "--tool", "reverse_detect_binary", "--path", target], {
  windowsHide: true, shell: false, stdio: ["ignore", "pipe", "pipe"], env,
});
let out = "", err = "";
child.stdout.on("data", c => { out += c; });
child.stderr.on("data", c => { err += c; });
child.on("close", code => {
  console.log(JSON.stringify({ code, out: out.slice(0, 900), err: err.slice(-900), envPy: { PYTHONPATH: env.PYTHONPATH, USERPROFILE: env.USERPROFILE } }));
});
