#!/usr/bin/env python3
"""
Pre-deployment gate: secrets, personal data and weak web-security settings.
It only reports. It never modifies files and never prints the matched value.
Append "guard:allow" to a line to accept a reviewed finding.
"""

import argparse
import re
import sys
from pathlib import Path

IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".venv", ".wrangler", "dist"}
SKIPPED_FILES = {"package-lock.json"}
MAX_BYTES = 2_000_000
ALLOW_MARK = "guard:allow"
SAFE_EMAIL_DOMAINS = {"example.com", "example.org", "users.noreply.github.com"}

SECRETS = {
    "GOOGLE_API_KEY": r"AIza[0-9A-Za-z_\-]{35}",
    "ANTHROPIC_API_KEY": r"sk-ant-[0-9A-Za-z_\-]{20,}",
    "OPENAI_API_KEY": r"sk-(?!ant-)(?:proj-)?[0-9A-Za-z_\-]{32,}",
    "GITHUB_TOKEN": r"(?:ghp|gho|ghs)_[0-9A-Za-z]{36}|github_pat_[0-9A-Za-z_]{40,}",
    "AWS_ACCESS_KEY_ID": r"\bAKIA[0-9A-Z]{16}\b",
    "PRIVATE_KEY": r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----",
}
LINE_RULES = [(name, re.compile(pattern)) for name, pattern in SECRETS.items()]
EVAL = re.compile(r"(?<![\w.])eval\s*\(")
CPF = re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@([A-Za-z0-9.\-]+\.[A-Za-z]{2,})")


def valid_cpf(text: str) -> bool:
    digits = [int(c) for c in text if c.isdigit()]
    if len(set(digits)) == 1:
        return False
    for size in (9, 10):
        total = sum(d * (size + 1 - i) for i, d in enumerate(digits[:size]))
        if digits[size] != (total * 10) % 11 % 10:
            return False
    return True


def html_findings(text: str) -> list:
    found = []
    csp = re.search(r"<meta[^>]+http-equiv=[\"']Content-Security-Policy[\"'][^>]*>", text, re.I)
    if not csp:
        found.append(("MISSING_CSP", 1))
    elif re.search(r"unsafe-(inline|eval)", csp.group(0)):
        found.append(("UNSAFE_CSP", text[: csp.start()].count("\n") + 1))
    for tag in re.finditer(r"<script\b[^>]*\bsrc=[\"'](?:https?:)?//[^>]*>", text, re.I):
        if "integrity=" not in tag.group(0):
            found.append(("MISSING_SRI", text[: tag.start()].count("\n") + 1))
    return found


def scan_file(path: Path, allowed_emails: set) -> list:
    if path.stat().st_size > MAX_BYTES:
        return [("FILE_TOO_LARGE_TO_SCAN", 1)]
    data = path.read_bytes()
    if b"\0" in data:  # binary
        return []
    text = data.decode("utf-8", errors="replace")
    lines = text.split("\n")
    found = []
    for number, line in enumerate(lines, start=1):
        found += [(name, number) for name, rule in LINE_RULES if rule.search(line)]
        if path.suffix.lower() in {".js", ".ts", ".mjs", ".py", ".html"} and EVAL.search(line):
            found.append(("DYNAMIC_EVAL", number))
        if any(valid_cpf(match) for match in CPF.findall(line)):
            found.append(("BRAZILIAN_CPF", number))
        for match in EMAIL.finditer(line):
            domain = match.group(1).lower()
            if domain not in SAFE_EMAIL_DOMAINS and match.group(0).lower() not in allowed_emails:
                found.append(("EMAIL_ADDRESS", number))
    if path.suffix.lower() in {".html", ".htm"}:
        found += html_findings(text)
    return [(rule, n) for rule, n in found if ALLOW_MARK not in lines[n - 1]]


def scan(root: Path, allowed_emails: set = frozenset()) -> list:
    results = []
    for path in sorted(root.rglob("*") if root.is_dir() else [root]):
        relative = path.relative_to(root) if root.is_dir() else Path(path.name)
        if IGNORED_DIRS.intersection(relative.parts[:-1]) or path.name in SKIPPED_FILES:
            continue
        if path.is_symlink() or not path.is_file():
            continue
        results += [(rule, str(relative), n) for rule, n in scan_file(path, allowed_emails)]
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", default=Path("."))
    parser.add_argument("--allow-email", action="append", default=[])
    args = parser.parse_args(argv)
    if not args.target.exists():
        print(f"error: {args.target} does not exist", file=sys.stderr)
        return 2
    findings = scan(args.target, {e.lower() for e in args.allow_email})
    for rule, file, line in findings:
        print(f"[{rule}] {file}:{line}")
    print(f"BLOCKED: {len(findings)} finding(s)." if findings else "PASS: no findings from the enabled rules.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
