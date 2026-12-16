# MCP Edge Gateway

A small, stateless **Model Context Protocol** server on **Cloudflare Workers**, built on the official TypeScript SDK v2. It serves both the `2026-07-28` stateless revision and clients that still use the 2025 `initialize` handshake.

```mermaid
flowchart LR
  C["MCP client"] -->|Streamable HTTP /mcp| O{"Origin check"}
  O --> A{"Bearer token<br/>(when configured)"}
  A --> S{"Body size limit"}
  S --> H["SDK handler<br/>schema validation"]
  H --> T1["review_service_spec"]
  H --> T2["screen_untrusted_input"]
```

## Run it

```bash
npm ci
npm test          # real MCP client against the Worker, both protocol eras
npm run dev       # http://localhost:8787/mcp
```

Try it with the MCP Inspector (`npx @modelcontextprotocol/inspector`), transport **Streamable HTTP**.

## Design decisions

| Decision | Why |
|---|---|
| Official SDK instead of hand-rolled JSON-RPC | Protocol revisions, notifications and error codes are handled by the maintained implementation. |
| Stateless server | No session store; any isolate can answer any request. |
| Schema validation with Zod | Invalid tool arguments never reach the business logic. |
| Protocol-free tool logic (`src/tools.js`) | Testable and reusable outside MCP. |

## Security notes and limits

- Without the `MCP_AUTH_TOKEN` secret the server is **open** (demo mode). Set it before exposing it.
- A static bearer token is not OAuth. For multi-user production use MCP authorization (OAuth).
- `screen_untrusted_input` is a heuristic signal, **not** a prompt-injection firewall.
- No rate limiting is built in; add Cloudflare rate limiting in front.
