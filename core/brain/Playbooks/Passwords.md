# Passwords without the headache

The agent must never store or ask for your passwords in chat.
Store passwords in a password manager, not in this Brain folder.

## If you do not have a password manager yet

Yap can install **Bitwarden** for you (free, works on Windows, phone and browser).

1. Open Bitwarden from the Start menu. Create a free account.
2. Pick a strong **master password** that you can remember. Write it on paper
   and keep the paper in a safe place at home. Do not save it on the computer.
3. Install the Bitwarden browser extension so it fills in logins for websites
   and apps for you.
4. Turn on **Windows Hello** (fingerprint, face or PIN) in Windows Settings →
   Accounts → Sign-in options. Use it for your computer and for Bitwarden unlock.

## What to tell your agent

- "Help me save this website login in my password manager." (Do not type the password in chat.)
- "I forgot my password for this website. Walk me through the reset steps."
- "Write me a short list of which accounts use the same email address."

## Rules for the agent

- Never write a password, recovery code, API key or token into the Brain, a log, a checkpoint or chat.
- If the user pastes a password, do not repeat it. Tell them to move it into their password manager and offer to help reset it if needed.
- If a password manager command-line tool is installed (`bw`, `op`, `keepassxc-cli`), use it only to copy a secret to the clipboard. Never print the secret.
- For account security, explain Windows Hello and two-step verification in plain words.
