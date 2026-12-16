# AI Engineering Portfolio

**Luciano Dias | SUN CODE .dev Solutions**: agents, MCP, orchestration and delivery guardrails.

[![CI](https://github.com/lucianodias-eng-suncode/suncode-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/lucianodias-eng-suncode/suncode-portfolio/actions/workflows/ci.yml)

Three small projects, each runnable in minutes, each with tests and an honest list of limits.

| Project | What it shows | Stack |
|---|---|---|
| [mcp-edge-gateway](mcp-edge-gateway/) | Stateless MCP server, schema validation, origin and token checks | JavaScript, MCP SDK v2, Cloudflare Workers |
| [multi-ai-orchestrator-core](multi-ai-orchestrator-core/) | Leases, provider fallback, hash-chained audit, SQL reporting | Python, SQLite, Docker |
| [ai-native-deploy-guard](ai-native-deploy-guard/) | Pre-deployment gate for secrets, personal data and web hardening | Python, GitHub Actions |

```mermaid
flowchart LR
  A["AI agents"] --> G["MCP gateway<br/>controlled tool access"]
  G --> O["Orchestrator<br/>coordination and audit"]
  O --> D["Deploy guard<br/>release gate"]
```

The diagram shows how the three concerns fit together; the projects are independent and not wired to each other.

## How these were built

With AI-assisted engineering. Design claims are backed by tests in CI, and each project documents what it does **not** do. They are demonstration code written for this portfolio; client work stays private.

## Contact

[digitalprojects.dev](https://www.digitalprojects.dev/) · contact@digitalprojects.dev

SUN CODE also builds web apps, digital menus, catalogs and multilingual sites.
