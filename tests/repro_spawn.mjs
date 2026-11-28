import { spawn } from "node:child_process";
const PYTHON = "C:\\Users\\Afranio\\AppData\\Local\\Programs\\Python\\Python312\\python.exe";
const CLI = "E:\\IA LOCAL\\GitHub\\ultron-reverse-engineering\\reverse_cli.py";
const target = "E:\\IA LOCAL\\GitHub\\ultron-reverse-engineering\\samples\\hello_v2.exe";
const env = {
  ...process.env,
  PYTHONIOENCODING: "utf-8",
  USERPROFILE: "C:\\Users\\Afranio",
  PYTHONPATH: "E:\\IA LOCAL\\GitHub\\ultron-reverse-engineering\\src;C:\\Users\\Afranio\\AppData\\Local\\Programs\\Python\\Python312\\Lib\\site-packages",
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
