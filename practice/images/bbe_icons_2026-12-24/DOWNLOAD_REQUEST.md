# Download request: three icons

Paste everything below the line into Claude Code in the tnr-tools repo.

---

Download these 3 public game images from their original addresses, exactly as listed, and save them under `practice/images/bbe_icons_2026-12-24/` in this repo. Use a plain download (curl or similar) from each address. If an address fails, skip it and list it at the end; don't look for the file anywhere else.

| Save as | Address |
|---|---|
| `the_blue_blade.png` | https://ui0arpl8sm.ufs.sh/f/9AC8Wsau3FA70kJB0D27Z.png |
| `gale_force_blast.webp` | https://ui0arpl8sm.ufs.sh/f/Hzww9EQvYURJ45MBIClYIif5CL8BKvMsOh2ZnmS7yHt0jTD3 |
| `void_pulse_barrage.webp` | https://ui0arpl8sm.ufs.sh/f/Hzww9EQvYURJuAg51aCyJLoOFkrcn4gxSwCfEQ9eMNXZlG8b |

The last two addresses have no file extension. Check the real type with `file` and change only the extension if it isn't the one above.

When done:
1. Print each saved file with its size and type, plus any that failed.
2. `git add practice/images/bbe_icons_2026-12-24`, commit with the message `Add three game icons`, and push to the branch `claude/bbe-sword-cards-xpfngp`. Don't push to main.
