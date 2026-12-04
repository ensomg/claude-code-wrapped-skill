---
name: wrapped
description: Generate "Claude Code Wrapped", a 24-second vertical story video (1080x1920, with music and voiceover) from the user's local Claude Code history. Use when the user types /wrapped, or asks for their Claude Code wrapped, year in review, usage recap or stats video. Optional argument: a year such as 2026.
---

# Claude Code Wrapped

Builds a Spotify-Wrapped-style story video plus a shareable card PNG from the user's own
Claude Code history. English only. Runs fully locally; no API keys, no ElevenLabs, no network
(except a one-time `pip install` on the very first run).

## Run it

1. Pick the year: the argument the user gave (`/wrapped 2025`), otherwise the current year.
2. Run (the script bootstraps its own virtualenv on first run, which takes about 30 seconds):

```powershell
python "$HOME/.claude/skills/wrapped/scripts/wrapped.py" <year>
```

   On macOS/Linux use `python3 ~/.claude/skills/wrapped/scripts/wrapped.py <year>`.

   - Rendering takes about 2 minutes (a bit longer on the first run while it reads your history). Run it in the background if your tool has a timeout under 10 minutes.
   - Output goes to `~/Claude-Wrapped/` as `claude-wrapped-<year>.mp4` and `claude-wrapped-<year>-card.png`.
   - The last two stdout lines are `VIDEO=<path>` and `CARD=<path>`.
   - `--demo` renders with bundled sample numbers instead of the user's data. `--stats-only` prints the numbers. `--no-audio` skips sound. `--out DIR` changes the output folder.

3. Deliver both files to the user (use `SendUserFile` when available, otherwise print the paths).
4. Reply in 2-3 lines in the user's language: the headline numbers (messages, tokens, longest streak, top model with its usual effort, persona) and where the files are.

## Rules

- Do not paste the user's project paths or prompts anywhere. The video intentionally shows only aggregate numbers, tool names, weekdays and the persona.
- If the script says it cannot read history, the user has no Claude Code sessions for that year. Suggest another year.
- If Python is older than 3.12, tell the user to install Python 3.12+ (the stats reader requires it).
- Never edit files outside `~/.claude/skills/wrapped/` and `~/Claude-Wrapped/`.
