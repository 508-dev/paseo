import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { once } from "node:events";
import { setTimeout as delay } from "node:timers/promises";

const [cli, endpoint, home, cwd] = process.argv.slice(2);
if (!cli || !endpoint || !home) {
  throw new Error("Usage: node smoke-official-client.mjs <cli> <endpoint> <client-home> [remote-cwd]");
}
const connection = ["--host", endpoint];
const env = { ...process.env, PASEO_HOME: home };
delete env.PASEO_AGENT_ID;
delete env.PASEO_WORKSPACE_ID;

function run(...args) {
  return JSON.parse(execFileSync(cli, [...connection, ...args, "--json"], {
    encoding: "utf8",
    env,
    stdio: ["ignore", "pipe", "pipe"],
    timeout: 40_000,
  }));
}

async function waitForConnection() {
  const deadline = Date.now() + 60_000;
  for (;;) {
    // HTTP can be healthy before the daemon accepts WebSocket sessions.
    try {
      const status = run("daemon", "status");
      assert.equal(status.connectedDaemon, "reachable");
      return;
    } catch (error) {
      const transient = /"DAEMON_(UNREACHABLE|REQUEST_TIMEOUT)"/.test(error.stderr ?? "");
      if (!transient || Date.now() >= deadline) throw error;
    }
    await delay(1_000);
  }
}

async function disconnectLogFollower(agentId) {
  const follower = spawn(cli, [...connection, "logs", agentId, "--follow", "--tail", "0"], {
    env,
    stdio: ["ignore", "pipe", "pipe"],
  });
  const exited = once(follower, "close");
  let output = "";
  const append = (chunk) => {
    output = (output + chunk).slice(-16_384);
  };
  follower.stdout.setEncoding("utf8").on("data", append);
  follower.stderr.setEncoding("utf8").on("data", append);
  try {
    for (let count = 0; !output.includes("Following logs"); count++) {
      if (count >= 100 || follower.exitCode !== null || follower.signalCode !== null) {
        throw new Error(`Official CLI did not start following logs. ${output}`);
      }
      await delay(100);
    }
    follower.kill("SIGINT");
    const result = await Promise.race([exited, delay(5_000, null, { ref: false })]);
    assert.ok(result, "Official CLI did not close the follow session");
  } finally {
    follower.kill("SIGKILL");
    await exited;
  }
}

await waitForConnection();
if (!cwd) process.exit(0);

const initial = "Official CLI compatibility check.";
const { agentId, provider } = run(
  "run", "--cwd", cwd, "--provider", "mock/e2e-fast-stream", "--no-wait", initial,
);
assert.ok(agentId);
assert.equal(provider, "mock");
assert.equal(run("wait", agentId, "--timeout", "20").status, "idle");
const transcript = () => run("logs", agentId).items;
const first = transcript();
assert.ok(first.some((item) => item.type === "user_message" && item.text === initial));
assert.ok(first.some((item) => item.type === "assistant_message" && item.text.trim()));

const approvalPrompt = "Emit synthetic plan approval.";
run("send", agentId, approvalPrompt, "--no-wait");
assert.equal(run("wait", agentId, "--timeout", "20").status, "permission");
const pending = () => run("permit", "ls").filter((item) => item.agentId === agentId);
const [permission] = pending();
assert.equal(permission?.name, "MockPlanApproval");

await disconnectLogFollower(agentId);
assert.deepEqual(pending(), [permission], "fresh CLI connection must read the same pending request");
const [decision] = run("permit", "allow", agentId, permission.id);
assert.equal(decision.requestId, permission.id);
assert.equal(decision.result, "allowed");
assert.equal(run("wait", agentId, "--timeout", "20").status, "idle");
assert.deepEqual(pending(), []);

const followUp = "Continue after the approved plan.";
run("send", agentId, followUp, "--no-wait");
assert.equal(run("wait", agentId, "--timeout", "20").status, "idle");
const continued = transcript();
const followUpIndex = continued.findIndex(
  (item) => item.type === "user_message" && item.text === followUp,
);
assert.ok(followUpIndex >= 0);
assert.ok(continued.slice(followUpIndex + 1).some(
  (item) => item.type === "assistant_message" && item.text.trim(),
));

run("send", agentId, "Hold a running shell tool call for 120000ms.", "--no-wait");
assert.equal(run("inspect", agentId).Status, "running");
assert.equal(run("stop", agentId).stoppedCount, 1);
assert.equal(run("wait", agentId, "--timeout", "20").status, "idle");
console.log("Official CLI sent messages, read replies and approval, reconnected, approved the plan, and stopped a running turn.");
