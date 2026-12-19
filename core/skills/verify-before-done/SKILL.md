---
name: verify-before-done
description: Run deterministic verification against the real output artifact before claiming completion. Use at the end of every coding, packaging, or media task.
---

# Verify Before Done

1. Test the exact artifact the user runs or opens (ZIP, installed profile, rendered MP4, built bundle), not only source files.
2. Confirm every referenced path, file, script, and link resolves.
3. Run the real entry point once (dry-run or isolated temp profile) and check its exit code.
4. Never edit a checker or test to mask a genuine failure.
5. Report exact commands, key outputs, checksums, and anything left unverified.
