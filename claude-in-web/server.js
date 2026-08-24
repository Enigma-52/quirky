const express = require("express");
const path = require("path");
const http = require("http");
const os = require("os");
const { WebSocketServer } = require("ws");
const pty = require("node-pty");

const PORT = process.env.PORT || 4577;
const PROJECT_DIR = process.env.WORKWAY_DIR || path.join(os.homedir(), "projects", "workway");
const SHELL = process.env.SHELL || "/bin/zsh";

const app = express();
app.use(express.static(path.join(__dirname, "public")));

const server = http.createServer(app);
const wss = new WebSocketServer({ server });

wss.on("connection", (ws) => {
  const term = pty.spawn(SHELL, ["-lic", "claude"], {
    name: "xterm-256color",
    cols: 80,
    rows: 24,
    cwd: PROJECT_DIR,
    env: process.env,
  });

  term.onData((data) => {
    if (ws.readyState === ws.OPEN) ws.send(JSON.stringify({ type: "data", data }));
  });

  term.onExit(() => {
    if (ws.readyState === ws.OPEN) ws.send(JSON.stringify({ type: "exit" }));
    ws.close();
  });

  ws.on("message", (msg) => {
    let parsed;
    try {
      parsed = JSON.parse(msg);
    } catch {
      return;
    }
    if (parsed.type === "data") {
      term.write(parsed.data);
    } else if (parsed.type === "resize") {
      term.resize(parsed.cols, parsed.rows);
    }
  });

  ws.on("close", () => {
    term.kill();
  });
});

server.listen(PORT, () => {
  console.log(`claude-in-web running at http://localhost:${PORT}`);
  console.log(`spawning claude in ${PROJECT_DIR}`);
});
