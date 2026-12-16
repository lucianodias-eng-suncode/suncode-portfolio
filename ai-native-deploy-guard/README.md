# AI-Native Deploy Guard

A dependency-free **pre-deployment gate** for fast, AI-assisted delivery: it blocks the build when it finds secrets, personal data or weak web-security settings.

```mermaid
flowchart LR
  P["Push or pull request"] --> G["GitHub Actions"]
  G --> S["guard/scanner.py"]
  S -->|findings| X["Build fails"]
  S -->|clean| D["Deploy may proceed"]
```

## Run it

```bash
python3 -m guard.scanner path/to/build
python3 -m unittest discover -s tests -t .
```

## Rules

| Area | Checks |
|---|---|
| Secrets | Google, OpenAI, Anthropic, GitHub and AWS key formats, private keys (all text files, including `.env`) |
| Personal data (LGPD/GDPR) | e-mail addresses, Brazilian CPF with check-digit validation |
| Code | dynamic `eval` |
| Web | missing or unsafe CSP meta tag, external scripts without Subresource Integrity |

Reviewed false positives are accepted with `guard:allow` on the same line, or `--allow-email`.

## Limits

Pattern-based: it reduces risk and does not prove a build safe. It does not rewrite files, strip metadata or set HTTP headers (see `samples/_headers` for headers to deploy). Keep GitHub secret scanning enabled as a second layer.
