<p align="center">
  <img src="assets/img/claude-orange.png" width="96" alt="Claude" />
</p>

<h1 align="center">Claude Code Wrapped</h1>

<p align="center">
  Type <code>/wrapped</code> and get a 24-second, music-backed story video of your year with Claude Code.<br/>
  Built from your own local history. Runs entirely on your machine.
</p>

<p align="center">
  <img src="docs/card.png" width="300" alt="Shareable summary card" />
  &nbsp;&nbsp;
  <img src="docs/story.png" width="760" alt="Story frames" />
</p>
<p align="center"><sub>Preview rendered from the bundled demo numbers (<code>--demo</code>), not from real usage.</sub></p>

---

## What you get

| Output | Details |
| --- | --- |
| `claude-wrapped-<year>.mp4` | 1080x1920 vertical video, 30 fps, 24.2 s, H.264 + AAC. Story-style progress bars, the Claude mark, an animated pixel mascot, an original music bed and a short English voiceover. |
| `claude-wrapped-<year>-card.png` | The final frame as a still, ready to post. |

Files land in `~/Claude-Wrapped/`.

### The story

1. **Intro** with the Claude mark
2. **Messages** exchanged with Claude
3. **Tokens** moved through the model
4. **Longest streak** and active days
5. **Your favorite tools**, ranked with animated bars
6. **Your models**: token share per model (Opus 5.5, Sonnet 5.5, Haiku 5.5 ...) with the **effort split** of each one, for example `MEDIUM 68%  HIGH 30%`
7. **Your type**: Early Bird, Daylight Coder, Golden Hour Hacker or Night Owl, from your peak hour
8. **The card**: top tools, busiest days, total tokens, top model and its usual effort level

## Install

Clone the repo straight into your Claude Code skills directory:

```bash
git clone https://github.com/ensomg/claude-code-wrapped-skill ~/.claude/skills/wrapped
```

On Windows PowerShell:

```powershell
git clone https://github.com/ensomg/claude-code-wrapped-skill "$HOME\.claude\skills\wrapped"
```

No git? Download the ZIP and unpack it so that `SKILL.md` sits at `~/.claude/skills/wrapped/SKILL.md`.

Start a new Claude Code session and the skill is available as `/wrapped`.

**Requirements:** Python 3.12 or newer on your PATH. Nothing else: on the first run the skill creates its own
virtual environment (`.venv/` inside the skill folder) and installs four small packages
(`pillow`, `numpy`, `imageio-ffmpeg`, `claude-code-wrapped==0.1.11`). That takes about 30 seconds, once.

## Use

```text
/wrapped          # current year
/wrapped 2025     # a specific year
```

Or run the script yourself:

```powershell
python ~/.claude/skills/wrapped/scripts/wrapped.py 2026
```

| Flag | Meaning |
| --- | --- |
| `YEAR` | Year to analyze. Default: current year. |
| `--out DIR` | Output folder. Default: `~/Claude-Wrapped`. |
| `--demo` | Use bundled sample numbers instead of your history. |
| `--stats-only` | Print the numbers that would be used, then exit. |
| `--no-audio` | Render a silent video. |

Rendering takes roughly one to two minutes on a laptop.

## Privacy

- Your history is read locally from `~/.claude/projects/` and never leaves your machine.
- The video shows aggregates only: counts, tool names, weekdays, peak hour, model names and effort levels. **No project paths, prompts or file names.**
- The only network access is the one-time `pip install` on first run.
- No API keys are needed. The voiceover and music are pre-rendered and ship inside `assets/audio/`, so nobody who uses this skill needs an ElevenLabs account.
- The stats reader is the open-source `claude-code-wrapped` package, pinned to version 0.1.11. It was code-reviewed before being pinned (local file reads only; no network, subprocess or write calls).

## How it works

```text
~/.claude/projects/*.jsonl ──► claude-code-wrapped (pinned) + a local model/effort pass ──► stats
                                                                  │
 assets/fonts + img (Figtree, Font Awesome, Claude mark) ─────────┤
                                                                  ▼
                              scripts/wrapped.py: Pillow + numpy draw 726 frames
                                                                  │
 assets/audio (music bed + 3 voice clips) ──► ffmpeg (imageio-ffmpeg) ──► .mp4
```

- **Model and effort split:** your transcripts record which model answered each turn and at which effort level. `wrapped.py` counts them locally (de-duplicated per message, aggregates only) and shows the share per model and the effort mix of each.
- **Mascot:** a small pixel-art mascot, drawn in code with an idle bob and blink. It appears on the intro, the number scenes and the closing card.
- **Frames:** drawn procedurally. Each scene has its own animated iridescent gradient, eased reveals, count-up numbers and cross-fades. The closing card follows a Wrapped-style layout.
- **Music:** `scripts/build_music.py` synthesizes the track (Am-F-C-G progression, pad, arpeggio, sub bass, drums, risers synced to scene changes) with NumPy only. Re-run it to compose a variation.
- **Voiceover:** three short, number-free English lines generated once with ElevenLabs and bundled, so playback never depends on your data or an account.

## Project layout

```text
wrapped/
├─ SKILL.md              instructions Claude follows when you type /wrapped
├─ README.md
├─ requirements.txt
├─ scripts/
│  ├─ wrapped.py         bootstrap, stats, rendering, mixing
│  └─ build_music.py     re-compose the music bed
├─ assets/
│  ├─ fonts/             Figtree (SIL OFL), Font Awesome Free solid
│  ├─ img/               Claude mark in white / orange / dark
│  └─ audio/             bed.mp3, vo_intro.mp3, vo_tools.mp3, vo_wrap.mp3
└─ docs/                 README previews (demo data)
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Could not read your Claude Code history` | You have no sessions for that year. Try another year. |
| `Python 3.12+ is required` | Install a newer Python and make sure `python` points to it. |
| First run seems stuck | It is installing packages. Wait about 30 seconds. |
| Numbers look low | Only history still on disk is counted. Claude Code may clean old sessions. |

## Credits and licenses

- **Claude** and the Claude mark are trademarks of Anthropic. The mark is used here only to identify the product the stats are about. This is an unofficial community tool and is not affiliated with or endorsed by Anthropic. Icon artwork via [Simple Icons](https://simpleicons.org).
- **Figtree** by Erik Kennedy, [SIL Open Font License 1.1](assets/fonts/Figtree-OFL.txt).
- **Font Awesome Free** icons and font, see [license](assets/fonts/FontAwesome-LICENSE.txt).
- **Stats reader:** [`claude-code-wrapped`](https://pypi.org/project/claude-code-wrapped/) (MIT).
- **Voiceover:** generated with ElevenLabs. **Music:** synthesized by `scripts/build_music.py`.
- The Wrapped-style format is inspired by year-in-review stories. No third-party artwork, logos or photos are used.

## License

Code: [MIT](LICENSE). Bundled fonts, icons and the Claude mark keep their own licenses and trademarks, see Credits above.
