# Security Policy

## Reporting a Vulnerability

If you discover a security issue in Yap, please do not open a public issue with exploit details.

Instead, report it privately via GitHub Security Advisories on this repository:
`https://github.com/arbhlabs/yap/security/advisories/new`

Include:
- The version or commit hash
- Steps to reproduce
- Impact assessment (for example: path traversal, unintended overwrite, credential leakage)

## Security Design

- The Windows one-line bootstrapper elevates with UAC once to allow winget installs (Python, Node.js). The rules, skills, Brain and hooks installer writes only under your user profile and does not require admin rights when run directly (`install_core.py` / `install.ps1`).
- All user-file modifications write timestamped backups and a SHA-256 rollback manifest before applying changes.
- Uninstall restores the true original file from the oldest manifest; rollback and uninstall never delete your Brain folder.
- Checkpoints redact common secret patterns before writing to disk.
- Private skills live in an external user-owned directory and are never shipped in this repository.
- Yap does not phone home, collect telemetry, or store credentials.
