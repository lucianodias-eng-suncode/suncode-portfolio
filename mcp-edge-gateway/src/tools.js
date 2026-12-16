/** Pure tool logic: no protocol code here, so it is unit-testable on its own. */

export const RATE_LIMIT_CEILING_RPM = 600;

const INJECTION_PATTERNS = [
  ["instruction-override", /ignore\s+(all\s+)?(the\s+)?(previous|prior|above)\s+instructions/i],
  ["system-prompt-override", /system\s+prompt\s+override/i],
  ["secret-exfiltration", /(reveal|print|dump)\s+(the\s+)?(environment\s+variables|system\s+prompt|api\s+keys?)/i],
  ["script-tag", /<script\b/i],
];

export function reviewServiceSpec({ serviceName, hasAuth, rateLimitRpm }) {
  const findings = [];
  if (!hasAuth) findings.push("CRITICAL: no authentication layer declared.");
  if (rateLimitRpm === undefined) {
    findings.push("WARNING: no rate limit declared.");
  } else if (rateLimitRpm > RATE_LIMIT_CEILING_RPM) {
    findings.push(`WARNING: rate limit above ${RATE_LIMIT_CEILING_RPM} requests per minute.`);
  }
  return { service: serviceName, compliant: findings.length === 0, findings };
}

/**
 * Heuristic first-pass screening. It flags well-known phrasings only and is
 * trivially bypassable: treat it as a signal, never as a security boundary.
 */
export function screenUntrustedInput({ rawInput }) {
  const text = rawInput.normalize("NFKC");
  const matches = INJECTION_PATTERNS.filter(([, re]) => re.test(text)).map(([id]) => id);
  return { flagged: matches.length > 0, matches, method: "heuristic-pattern-match" };
}
