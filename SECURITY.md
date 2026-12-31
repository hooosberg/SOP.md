# Security Policy

## Scope

`SOP.md` is a plain-text workflow specification and a zero-dependency Python 3.9+ reference package (`sop-md`).

## Reporting a Vulnerability

Please do not open a public issue for undisclosed security vulnerabilities (for example, path traversal, command/hook injection in `integrations/`, or bypasses in `sop_md/core/governance.py` / `sanitize`).

Report privately via:
1. **GitHub Security Advisories** (preferred): **Security → Advisories → Report a vulnerability** on this repository.
2. **Email**: `zikedece@proton.me` with subject `[SOP.md Security] <short summary>`.

Include the `sop-md` version, OS/Python version, minimal reproduction steps, and impact.

## Trust Model

`trails.log` assumes a Git-reviewed local workspace. Require human review before recording `[x]` vetoes from untrusted external output, and note that `sop-md sanitize` is a lightweight pre-commit hygiene check rather than a replacement for dedicated secret scanners such as `gitleaks` or `trufflehog`.
