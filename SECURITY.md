# Security Policy

## Reporting a Vulnerability

If you discover a security issue in Agent Stack, please do not open a public issue with exploit details.

Instead, report it privately via GitHub Security Advisories on this repository:
`https://github.com/arbhlabs/agent-stack/security/advisories/new`

Include:
- The version or commit hash
- Steps to reproduce
- Impact assessment (for example: path traversal, unintended overwrite, credential leakage)

## Security Design

- Agent Stack never requires administrator or root privileges.
- All user-file modifications write timestamped backups and a SHA-256 rollback manifest before applying changes.
- Checkpoints redact common secret patterns before writing to disk.
- Private skills live in an external user-owned directory and are never shipped in this repository.
- Agent Stack does not phone home, collect telemetry, or store credentials.
