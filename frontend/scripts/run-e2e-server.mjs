import { spawn } from "node:child_process";
import { cp, mkdtemp, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "..");
const rootDir = path.resolve(frontendDir, "..");
const backendDir = path.resolve(rootDir, "backend");

const npmCommand = process.platform === "win32"
  ? process.env.ComSpec || "cmd.exe"
  : "npm";
const pythonCommand = process.platform === "win32"
  ? path.resolve(backendDir, ".venv", "Scripts", "python.exe")
  : path.resolve(backendDir, ".venv", "bin", "python");

let serverProcess;
let staticDir = "";

const runCommand = (command, args, cwd, extraEnv = {}, useShell = false) =>
  new Promise((resolve, reject) => {
    const child = spawn(command, args, {
      cwd,
      env: { ...process.env, ...extraEnv },
      stdio: "inherit",
      shell: useShell,
    });

    child.on("exit", (code) => {
      if (code === 0) {
        resolve();
        return;
      }
      reject(new Error(`${command} ${args.join(" ")} exited with code ${code ?? "null"}`));
    });
    child.on("error", reject);
  });

const cleanup = async () => {
  if (serverProcess && !serverProcess.killed) {
    serverProcess.kill("SIGTERM");
  }
  if (staticDir) {
    await rm(staticDir, { recursive: true, force: true });
  }
};

const shutdown = async () => {
  await cleanup();
  process.exit(0);
};

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);

try {
  await runCommand(
    npmCommand,
    process.platform === "win32" ? ["/d", "/s", "/c", "npm run build"] : ["run", "build"],
    frontendDir
  );
  staticDir = await mkdtemp(path.join(os.tmpdir(), "pm-frontend-static-"));
  await cp(path.resolve(frontendDir, "out"), staticDir, { recursive: true });

  serverProcess = spawn(
    pythonCommand,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "3000"],
    {
      cwd: backendDir,
      env: {
        ...process.env,
        STATIC_DIR: staticDir,
        SESSION_SECRET: process.env.SESSION_SECRET ?? "e2e-session-secret",
        APP_PASSWORD: process.env.APP_PASSWORD ?? "Harbor!Slate47Mint",
      },
      stdio: "inherit",
    }
  );

  serverProcess.on("exit", async (code) => {
    await cleanup();
    process.exit(code ?? 0);
  });
  serverProcess.on("error", async (error) => {
    console.error(error);
    await cleanup();
    process.exit(1);
  });
} catch (error) {
  console.error(error);
  await cleanup();
  process.exit(1);
}
