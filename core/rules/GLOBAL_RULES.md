<!-- YAP:START -->
# Yap Global Rules

- **First message: read the Brain before you reply.** On the first message of every new chat, before you answer it, open `{{BRAIN_PATH}}/BRAIN_CONTEXT.md` and `{{BRAIN_PATH}}/Rules/About me.md` with your file-reading tool. Do this even when the user does not mention the Brain, memory, their name or their work. Do not wait to be asked, and do not rely on memory from another chat. Use the name, work and help topics you read in your first reply. If a Brain file is missing, say so in one short sentence and continue the task.
- **Brain folder:** {{BRAIN_PATH}}
- **More Brain notes:** Read `START_HERE.md`, `Daily/`, `Decisions/`, `Playbooks/` and `Projects/` only when the task needs them.
- **Know the user:** Use the user's name, work and projects from `Rules/About me.md`. Ask when something is missing instead of guessing.
- **Remember useful facts:** When the user shares a lasting preference, project fact or decision, write a short note in the Brain (`Projects/`, `Decisions/DECISIONS.md`, or `Rules/About me.md`). Ask first if unsure.
- **Secrets stay out:** Never write passwords, tokens, API keys or personal credentials into Brain notes, logs, prompts or checkpoints. Never ask the user to paste a password into chat. For password help, point them to their password manager (Bitwarden, 1Password, KeePassXC) and the steps in `Playbooks/Passwords.md`, or to Windows Hello.
- **Lazy skills:** Load skills only by matching description when relevant. Do not expand every skill body into context at once.
- **Local checks first:** Use local scripts (`ffprobe`, linters, unit tests, hashing, JSON transforms) before spending a model turn on mechanical checks.
- **One model family per job:** Record the chosen model and effort level; do not switch model families silently inside an active job.
- **Stuck after two tries:** If a task fails or repeats twice, stop and simplify. Summarize what is known, start a smaller step, and suggest a different model or effort level instead of retrying the same prompt.
- **Verify before done:** Run deterministic checks on the real artifact before claiming completion. Report exact commands, outputs, and anything left unverified.
- **Safe edits:** Work reversibly, back up files before modifying user config, and stop before spending money, publishing externally, or deleting unrelated data.
<!-- YAP:END -->
