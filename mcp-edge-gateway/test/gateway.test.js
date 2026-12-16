import { test } from "node:test";
import assert from "node:assert/strict";
import { Client, StreamableHTTPClientTransport } from "@modelcontextprotocol/client";
import worker from "../src/index.js";

const URL_ = "http://localhost:8787/mcp";

/** Real MCP client wired straight into the Worker's fetch handler: no network. */
async function connect(options = {}, env = {}) {
  const transport = new StreamableHTTPClientTransport(new URL(URL_), {
    fetch: (input, init) => worker.fetch(new Request(input, init), env),
  });
  const client = new Client({ name: "test", version: "1.0.0" }, options);
  await client.connect(transport);
  return client;
}

for (const [label, options] of [
  ["2025 handshake", {}],
  ["2026-07-28 stateless", { versionNegotiation: { mode: { pin: "2026-07-28" } } }],
]) {
  test(`lists and calls tools (${label})`, async () => {
    const client = await connect(options);
    const { tools } = await client.listTools();
    assert.deepEqual(tools.map((t) => t.name).sort(), ["review_service_spec", "screen_untrusted_input"]);

    const result = await client.callTool({
      name: "review_service_spec",
      arguments: { serviceName: "billing-webhook", hasAuth: true, rateLimitRpm: 120 },
    });
    assert.equal(JSON.parse(result.content[0].text).compliant, true);
    await client.close();
  });
}

test("rejects arguments that violate the schema", async () => {
  const client = await connect();
  const result = await client
    .callTool({ name: "review_service_spec", arguments: { serviceName: "x" } })
    .catch((error) => ({ isError: true, error }));
  assert.equal(result.isError, true);
  await client.close();
});

const post = (headers = {}, body = "{}", env = {}) =>
  worker.fetch(new Request(URL_, { method: "POST", headers, body }), env);

test("enforces origin, token and payload limit", async () => {
  assert.equal((await post({ Origin: "https://evil.example" })).status, 403);
  assert.equal((await post({}, "{}", { MCP_AUTH_TOKEN: "t" })).status, 401);
  assert.equal((await post({}, "x".repeat(40_000))).status, 413);
});
