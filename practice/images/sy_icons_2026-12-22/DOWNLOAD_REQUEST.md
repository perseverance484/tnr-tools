# Download request: two icons

Paste everything below the line into Claude Code in the tnr-tools repo.

---

Download these 2 public game images from their original addresses, exactly as listed, and save them under `practice/images/sy_icons_2026-12-22/` in this repo. Use a plain download (curl or similar) from each address. If an address fails, skip it and list it at the end; don't look for the file anywhere else.

| Save as | Address |
|---|---|
| `phantom_gale.webp` | https://ui0arpl8sm.ufs.sh/f/Hzww9EQvYURJ1M9X4h6bo95WClq4K0wxZUmJcvThgdVenO3P |
| `subaku_mask.png` | https://ui0arpl8sm.ufs.sh/f/2tQGshcQwDmMsl42Xgipp.png |

The first address has no file extension. Check the real type with `file` and change only the extension if it isn't the one above.

When done:
1. Print each saved file with its size and type, plus any that failed.
2. `git add practice/images/sy_icons_2026-12-22`, commit with the message `Add two game icons`, and push to the branch `claude/project-thread-g18t87` (create it from main if it doesn't exist). Don't push to main.
