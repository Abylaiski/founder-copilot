---
name: fc-anti-slop
description: >-
  Deterministic RU/EN text, Work Chat/DM (Telegram/Slack), and frontend UI Anti-Slop auditor and auto-cleaner. Catches non-keyboard Unicode, robo chat openers, memo-in-chat outlines, AI cliches, low burstiness, and cookie-cutter UI gradients.
---

# Founder Copilot: Anti-Slop Auditor (`fc-anti-slop`)

Thin entry skill into `founder-copilot`. Use before sending outbound chat/DM messages, publishing docs/posts, or shipping frontend UI.

## Commands
- **Work Chat / Telegram / Slack DM draft (auto-clean + robo-tone check):**
  `python3 ../../scripts/anti_slop_audit.py --text "<draft>" --profile chat --fix --json`
- **Markdown / Email / Post (`human` profile):**
  `python3 ../../scripts/anti_slop_audit.py --file <path> --profile human --fix`
- **Formatted Office Doc (Word/PDF/PPTX typography allowed, zero-width banned):**
  `python3 ../../scripts/anti_slop_audit.py --file <path> --profile doc`
- **Frontend UI (`.html`, `.css`, `.jsx`, `.tsx`, `.vue`, `.svelte`):**
  `python3 ../../scripts/anti_slop_audit.py --file <path> --mode ui`

## Register Law
Target `slop_score <= 20` (and `0` for outbound Work Chat/DM). Mirror the principal's real voice and counterpart tone; ban nested `1. / -` memos in chat, stiff openers (`Привет!`, `Принял, спасибо.`), clerical filler, and non-keyboard Unicode (`—`, `«»`, `…`, `→`).
