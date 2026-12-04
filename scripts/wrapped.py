#!/usr/bin/env python3
"""Claude Code Wrapped: turns your local Claude Code history into a 20s story video.

Everything runs locally. No network access except `pip install` on the very first run.

Usage:
    python wrapped.py [YEAR] [--out DIR] [--demo] [--stats-only] [--no-audio]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import venv
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
VENV = ROOT / ".venv"
REQS = ["pillow>=10", "numpy>=1.26", "imageio-ffmpeg>=0.5", "claude-code-wrapped==0.1.11"]


# ----------------------------------------------------------------------------
# 0. Self-bootstrapping environment (first run installs into <skill>/.venv)
# ----------------------------------------------------------------------------
def venv_python() -> Path:
    return VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def in_venv() -> bool:
    try:
        return Path(sys.prefix).resolve() == VENV.resolve()
    except OSError:
        return False


def bootstrap() -> None:
    if in_venv():
        return
    if sys.version_info < (3, 12):
        sys.exit("Python 3.12+ is required (claude-code-wrapped needs it).")
    py = venv_python()
    if not py.exists():
        print("First run: creating environment (one-time, ~30s)...", flush=True)
        venv.EnvBuilder(with_pip=True, clear=False).create(VENV)
        subprocess.check_call([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", *REQS])
    sys.exit(subprocess.call([str(py), str(Path(__file__).resolve()), *sys.argv[1:]]))


# ----------------------------------------------------------------------------
# 1. Stats
# ----------------------------------------------------------------------------
DEMO = {
    "year": 2026, "total_messages": 48210, "total_user_messages": 21480, "total_sessions": 164,
    "total_tokens": 5_300_000_000, "active_days": 112, "streak_longest": 17, "most_active_hour": 22,
    "primary_model": "Opus",
    "top_tools": {"Bash": 8120, "Read": 3410, "Edit": 2890, "Write": 1450, "Grep": 1210},
    "models": [
        {"id": "claude-opus-5-5", "tokens": 3_400_000_000, "msgs": 9100, "effort": {"medium": 6200, "high": 2700, "low": 200}},
        {"id": "claude-sonnet-5-5", "tokens": 1_300_000_000, "msgs": 6400, "effort": {"medium": 5900, "high": 500}},
        {"id": "claude-opus-4-8", "tokens": 450_000_000, "msgs": 1500, "effort": {"medium": 1100, "high": 400}},
        {"id": "claude-haiku-5-5", "tokens": 150_000_000, "msgs": 900, "effort": {"medium": 900}},
    ],
    "weekday_distribution": [3100, 8200, 9400, 7600, 6900, 2500, 1900],
    "hourly_distribution": [3000, 2100, 900, 200, 50, 20, 40, 100, 400, 900, 1500, 1800, 1400, 1700, 2100,
                            2300, 2200, 1900, 2000, 2400, 3100, 4200, 5600, 4300],
}


def load_stats(year: int) -> dict:
    code = ("import sys\nfrom claude_code_wrapped.main import main\n"
            f"sys.argv=['x','--json','{year}']\nmain()\n")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", env=env)
    if r.returncode != 0 or not r.stdout.strip():
        sys.exit(f"Could not read your Claude Code history for {year}.\n{(r.stderr or r.stdout)[-400:]}")
    return json.loads(r.stdout)


def model_stats(year: int) -> list[dict]:
    """Per-model tokens and effort split, read straight from the local transcripts (aggregates only)."""
    root = Path.home() / ".claude" / "projects"
    stamp = f'"timestamp":"{year}'
    best: dict = {}
    for path in root.rglob("*.jsonl"):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"type":"assistant"' not in line or stamp not in line:
                        continue
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    m = o.get("message") or {}
                    mod, u = m.get("model"), m.get("usage") or {}
                    if not mod or mod.startswith("<"):
                        continue
                    tok = sum(int(u.get(k) or 0) for k in ("input_tokens", "output_tokens",
                                                           "cache_creation_input_tokens", "cache_read_input_tokens"))
                    key = m.get("id") or o.get("uuid") or id(line)
                    eff = o.get("perTurnEffort") or o.get("effort") or "default"
                    if key not in best or tok >= best[key][0]:
                        best[key] = (tok, mod, eff)
        except OSError:
            continue
    agg: dict = {}
    for tok, mod, eff in best.values():
        a = agg.setdefault(mod, {"id": mod, "tokens": 0, "msgs": 0, "effort": {}})
        a["tokens"] += tok
        a["msgs"] += 1
        a["effort"][eff] = a["effort"].get(eff, 0) + 1
    return sorted(agg.values(), key=lambda a: -a["tokens"])


def pretty_model(mid: str) -> str:
    import re
    m = re.match(r"claude-(opus|sonnet|haiku|fable)-(\d+)(?:-(\d{1,2}))?(?:-\d{6,8})?$", mid)
    if m:
        ver = m.group(2) + (f".{m.group(3)}" if m.group(3) else "")
        return f"{m.group(1).title()} {ver}"
    return mid.replace("claude-", "").replace("-", " ").title()


def fmt_int(n) -> str:
    return f"{int(n):,}"


def fmt_big(n: float) -> str:
    if n >= 1e9:
        return f"{n / 1e9:.1f}B"
    if n >= 1e8:
        return f"{n / 1e6:.0f}M"
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.0f}K"
    return str(int(n))


def hour12(h: int) -> str:
    return f"{(h % 12) or 12} {'AM' if h < 12 else 'PM'}"


PERSONAS = [  # (name, icon, blurb, test(hour))
    ("Early Bird", "sun", "You ship before the world wakes up.", lambda h: 5 <= h < 9),
    ("Daylight Coder", "bolt", "Nine to five, tokens on fire.", lambda h: 9 <= h < 17),
    ("Golden Hour Hacker", "cloud", "You build when the light turns gold.", lambda h: 17 <= h < 21),
    ("Night Owl", "moon", "The quiet hours are your sanctuary.", lambda h: True),
]


def derive(s: dict) -> dict:
    h = int(s.get("most_active_hour", 21))
    name, icon, blurb, _ = next(p for p in PERSONAS if p[3](h))
    tools = sorted(s.get("top_tools", {}).items(), key=lambda kv: -kv[1])[:5]
    days_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    wd = s.get("weekday_distribution") or [0] * 7
    top_days = [days_en[i] for i in sorted(range(7), key=lambda i: -wd[i])[:5]]
    model = s.get("primary_model") or "Claude"
    raw = s.get("models") or []
    tot = sum(m["tokens"] for m in raw) or 1
    models = []
    for m in raw[:4]:
        n = sum(m["effort"].values()) or 1
        eff = sorted(m["effort"].items(), key=lambda kv: -kv[1])
        models.append(dict(name=pretty_model(m["id"]), pct=round(100 * m["tokens"] / tot), tokens=m["tokens"],
                           efforts=[(k, round(100 * v / n)) for k, v in eff if v / n >= 0.03][:3]))
    if not models:
        models = [dict(name=model, pct=100, tokens=float(s.get("total_tokens", 0)), efforts=[])]
    all_eff: dict = {}
    for m in raw:
        for k, v in m["effort"].items():
            all_eff[k] = all_eff.get(k, 0) + v
    top_eff = max(all_eff, key=all_eff.get) if all_eff else ""
    return dict(models=models, top_effort=top_eff,
                top_model_eff=(models[0]["efforts"][0][0] if models[0]["efforts"] else ""),
        year=s.get("year", date.today().year),
        messages=int(s.get("total_messages", 0)),
        tokens=float(s.get("total_tokens", 0)),
        streak=int(s.get("streak_longest", 0)),
        active_days=int(s.get("active_days", 0)),
        peak=hour12(h), persona=name, persona_icon=icon, persona_blurb=blurb,
        tools=tools or [("Bash", 1)], top_days=top_days,
        model=models[0]["name"],
    )


# ----------------------------------------------------------------------------
# 2. Rendering
# ----------------------------------------------------------------------------
def render(d: dict, out_dir: Path, with_audio: bool = True, still: float | None = None) -> tuple[Path, Path]:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    import imageio_ffmpeg

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    W, H, FPS, DUR = 1080, 1920, 30, 24.2
    N = int(DUR * FPS)

    BOLD = lambda s: ImageFont.truetype(str(ASSETS / "fonts/figtree-800.ttf"), s)
    REG = lambda s: ImageFont.truetype(str(ASSETS / "fonts/figtree-400.ttf"), s)
    FA = lambda s: ImageFont.truetype(str(ASSETS / "fonts/fa-solid.ttf"), s)
    IC = dict(chip="", msg="", bolt="", fire="", term="", moon="", sun="", cloud="")
    ORANGE = (217, 119, 87)
    PEACH = (240, 164, 134)

    logos: dict = {}

    def logo(name: str, size: int, alpha: float = 1.0):
        key = (name, size)
        if key not in logos:
            logos[key] = (Image.open(ASSETS / f"img/claude-{name}.png").convert("RGBa")
                           .resize((size, size), Image.LANCZOS).convert("RGBA"))
        im = logos[key]
        if alpha < 1.0:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        return im

    def put_logo(ov, name, cx, cy, size, alpha=1.0, dy=0):
        if alpha <= 0.01:
            return
        im = logo(name, size, alpha)
        ov.alpha_composite(im, (int(cx - size / 2), int(cy - size / 2 + dy)))

    MASCOT = ["...XXXXXXXXXXXX...",
              "...XXXXXXXXXXXX...",
              "...XXKKXXXXKKXX...",
              "...XXKKXXXXKKXX...",
              "XXXXXXXXXXXXXXXXXX",
              "...XXXXXXXXXXXX...",
              "...XX.XX..XX.XX..."]

    def mascot(img, cx, cy, cell, color, alpha, t, dy=0.0):
        """Pixel-art Claude Code style mascot with idle bob and blink."""
        if alpha <= 0.01:
            return
        w, h = len(MASCOT[0]) * cell, len(MASCOT) * cell
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(layer)
        blink = (t % 3.4) < 0.12
        for r, row in enumerate(MASCOT):
            for c, ch in enumerate(row):
                if ch == "X" or (ch == "K" and blink):
                    fill = color
                elif ch == "K":
                    fill = (20, 20, 24)
                else:
                    continue
                d2.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1], fill=fill + (255,))
        if alpha < 1:
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
        bob = math.sin(t * 3.2) * cell * 0.35
        img.alpha_composite(layer, (int(cx - w / 2), int(cy - h / 2 + dy + bob)))

    SC = [
        (0.0, 3.7, "intro", (0.85, 0.28, 0.30)),
        (3.7, 6.8, "msg", (0.08, 0.50, 0.33)),
        (6.8, 9.3, "tok", (0.15, 0.40, 0.90)),
        (9.3, 11.4, "streak", (0.88, 0.36, 0.10)),
        (11.4, 14.3, "tool", (0.55, 0.28, 0.85)),
        (14.3, 18.0, "models", (0.10, 0.42, 0.52)),
        (18.0, 21.0, "owl", (0.20, 0.22, 0.65)),
        (21.0, DUR, "final", (0.80, 0.30, 0.25)),
    ]
    WHITE = (255, 255, 255)
    ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3
    show_bars = [True]

    # backgrounds ------------------------------------------------------------
    sw, sh = 270, 480
    yy, xx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    grain = np.random.default_rng(3).normal(0, 0.03, (H, W, 1)).astype(np.float32)

    def to_img(lo, g=1.0):
        im = Image.fromarray((np.clip(lo, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        arr = np.asarray(im).astype(np.float32) / 255 + grain * g
        return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))

    def make_bg(t, base):
        cx = sw * (0.55 + 0.10 * math.sin(t * 0.7))
        cy = sh * (0.34 + 0.06 * math.cos(t * 0.5))
        r = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.2) ** 2)
        a = np.arctan2(yy - cy, xx - cx)
        ph = t * 0.9
        tt = r / 65 + 0.35 * np.sin(a * 2 + r / 48 + ph) + 0.4 * np.sin(xx / 42 + yy / 58 + ph * 0.7)
        ch = lambda p: 0.5 + 0.5 * np.sin(tt * 2.2 + p)
        rgb = np.stack([ch(0.2) * 0.95, ch(2.3) * 0.75, ch(4.4) * 0.95], -1)
        lum = (0.55 + 0.45 * np.sin(tt * 1.1))[..., None]
        rgb = (0.16 * rgb + 0.84 * np.array(base, np.float32) * lum) * 0.85
        v = np.clip(1 - 0.35 * (((yy - sh / 2) / (sh / 2)) ** 2), 0, 1)[..., None]
        return to_img(rgb * v)

    def holo_bg(t):
        cx, cy = sw * 0.62, sh * 0.30
        ang = np.arctan2(yy - cy, xx - cx)
        r = np.sqrt((xx - cx) ** 2 + ((yy - cy) * 1.1) ** 2)
        warp = 14 * np.sin(ang * 3 + t * 0.6) + 10 * np.sin(yy / 23 + xx / 31 + t * 0.5)
        k = (r + warp) / 34.0 - t * 0.25
        pal = np.array([[0.74, 0.20, 0.17], [0.95, 0.45, 0.22], [0.86, 0.30, 0.25], [0.20, 0.62, 0.38],
                        [0.14, 0.45, 0.85], [0.35, 0.30, 0.80], [0.74, 0.20, 0.17]], np.float32)
        kk = k % 6.0
        i0 = np.floor(kk).astype(int)
        fr = (kk - i0)[..., None]
        fr = fr * fr * (3 - 2 * fr)
        rgb = pal[i0] * (1 - fr) + pal[i0 + 1] * fr
        rgb = rgb * (0.65 + 0.45 * (0.5 + 0.5 * np.sin(k * 2.0 + 1.0))[..., None])
        f = np.clip((yy - 205) / 55, 0, 1)[..., None]
        rgb = rgb * (1 - f) + np.array([0.105, 0.105, 0.11], np.float32) * f
        return to_img(rgb, 1.2)

    # drawing helpers ---------------------------------------------------------
    rgba = lambda c, a: (c[0], c[1], c[2], int(255 * max(0, min(1, a))))

    def txt(dr, xy, s, font, c, a=1, anchor="mm", dy=0):
        dr.text((xy[0], xy[1] + dy), s, font=font, fill=rgba(c, a), anchor=anchor)

    def appear(lt, delay, dur=0.7):
        p = ease((lt - delay) / dur)
        return p, (1 - p) * 60

    def bars(dr, t):
        n = len(SC)
        gap, x0, x1 = 10, 54, W - 54
        bw = (x1 - x0 - gap * (n - 1)) / n
        for i, (s, e, *_r) in enumerate(SC):
            x = x0 + i * (bw + gap)
            dr.rounded_rectangle([x, 56, x + bw, 62], 3, fill=(255, 255, 255, 70))
            p = min(max((t - s) / (e - s), 0), 1)
            if p > 0:
                dr.rounded_rectangle([x, 56, x + bw * p, 62], 3, fill=(255, 255, 255, 235))

    def big_stat(ov, dr, lt, icon, label, value, sub, mcolor=ORANGE):
        p, dy = appear(lt, 0.05)
        txt(dr, (W // 2, 560), IC[icon], FA(150), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.25)
        txt(dr, (W // 2, 760), label, BOLD(56), WHITE, p * 0.85, dy=dy)
        p, dy = appear(lt, 0.45)
        txt(dr, (W // 2, 1010), value(lt), BOLD(250), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.9)
        txt(dr, (W // 2, 1230), sub, REG(54), WHITE, p * 0.85, dy=dy)
        p, dy = appear(lt, 1.1)
        mascot(ov, W // 2, 1590, 14, mcolor, p, lt, dy)

    # scenes ---------------------------------------------------------------
    def s_intro(ov, dr, lt):
        p, dy = appear(lt, 0.0)
        put_logo(ov, "white", W // 2, 620, 230, p, dy)
        p, dy = appear(lt, 0.35)
        txt(dr, (W // 2, 880), "Claude Code", BOLD(130), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.6)
        txt(dr, (W // 2, 1060), "Wrapped", BOLD(230), WHITE, p, dy=dy)
        p, dy = appear(lt, 1.0)
        txt(dr, (W // 2, 1270), str(d["year"]), BOLD(120), WHITE, p * 0.9, dy=dy)
        p, dy = appear(lt, 1.6)
        txt(dr, (W // 2, 1450), "Your year, in numbers.", REG(50), WHITE, p * 0.85, dy=dy)
        p, dy = appear(lt, 1.9)
        mascot(ov, W // 2, 1660, 16, WHITE, p, lt, dy)

    def s_msg(ov, dr, lt):
        big_stat(ov, dr, lt, "msg", "You exchanged", lambda l: fmt_int(d["messages"] * ease(l / 1.6)), "messages with Claude")

    def s_tok(ov, dr, lt):
        big_stat(ov, dr, lt, "bolt", "You moved", lambda l: fmt_big(d["tokens"] * ease(l / 1.4)), "tokens through the model")

    def s_streak(ov, dr, lt):
        big_stat(ov, dr, lt, "fire", "Your longest streak", lambda l: str(int(round(d["streak"] * ease(l / 1.2)))),
                 f"days in a row  ·  {d['active_days']} active days", mcolor=WHITE)

    def s_tool(ov, dr, lt):
        p, dy = appear(lt, 0.0)
        txt(dr, (W // 2, 330), IC["term"], FA(120), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.15)
        txt(dr, (W // 2, 480), "Your favorite tools", BOLD(60), WHITE, p, dy=dy)
        mx = max(v for _, v in d["tools"]) or 1
        for i, (n, v) in enumerate(d["tools"]):
            p, dy = appear(lt, 0.35 + 0.18 * i, 0.6)
            y = 720 + i * 190
            txt(dr, (110, y), str(i + 1), BOLD(70), WHITE, p, anchor="lm", dy=dy)
            txt(dr, (200, y - 28), n[:18], BOLD(64), WHITE, p, anchor="lm", dy=dy)
            bw = 700 * (v / mx) * ease((lt - 0.5 - 0.18 * i) / 1.0)
            yb = y + 40 + dy
            dr.rounded_rectangle([200, yb, 900, yb + 18], 9, fill=rgba(WHITE, 0.18 * p))
            if bw > 4:
                dr.rounded_rectangle([200, yb, 200 + bw, yb + 18], 9, fill=rgba(WHITE, 0.95 * p))
            txt(dr, (970, y - 28), fmt_int(v), REG(46), WHITE, p * 0.9, anchor="rm", dy=dy)

    def s_models(ov, dr, lt):
        p, dy = appear(lt, 0.0)
        txt(dr, (W // 2, 270), IC["chip"], FA(110), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.15)
        txt(dr, (W // 2, 400), "Your models", BOLD(64), WHITE, p, dy=dy)
        ms = d["models"]
        step = 330 if len(ms) >= 4 else 380
        for i, m in enumerate(ms):
            p, dy = appear(lt, 0.3 + 0.22 * i, 0.65)
            y = 560 + i * step
            txt(dr, (90, y), m["name"], BOLD(78), WHITE, p, anchor="lm", dy=dy)
            nw = BOLD(78).getlength(m["name"])
            txt(dr, (90 + nw + 24, y + 12), f"{fmt_big(m['tokens'])} tokens", REG(34), WHITE, p * 0.7, anchor="lm", dy=dy)
            share = int(round(m["pct"] * ease((lt - 0.45 - 0.22 * i) / 1.0)))
            txt(dr, (990, y), f"{share}%", BOLD(78), WHITE, p, anchor="rm", dy=dy)
            yb = y + 62 + dy
            dr.rounded_rectangle([90, yb, 990, yb + 22], 11, fill=rgba(WHITE, 0.18 * p))
            bw = 900 * (m["pct"] / 100) * ease((lt - 0.45 - 0.22 * i) / 1.0)
            if bw > 6:
                dr.rounded_rectangle([90, yb, 90 + max(bw, 22), yb + 22], 11, fill=rgba(WHITE, 0.95 * p))
            x = 90
            for k, v in m["efforts"]:
                label = f"{k.upper()} {v}%"
                f = BOLD(28)
                wlab = f.getlength(label) + 44
                dr.rounded_rectangle([x, yb + 50, x + wlab, yb + 98], 24, outline=rgba(WHITE, 0.75 * p), width=2)
                txt(dr, (x + wlab / 2, yb + 74), label, f, WHITE, p * 0.95)
                x += wlab + 14
        if d["top_effort"]:
            p, dy = appear(lt, 1.5)
            txt(dr, (W // 2, 1780), f"Most of your turns ran on {d['top_effort'].upper()} effort", REG(44), WHITE, p * 0.85, dy=dy)

    def s_owl(ov, dr, lt):
        p, dy = appear(lt, 0.0)
        txt(dr, (W // 2, 600), IC[d["persona_icon"]], FA(220), WHITE, p, dy=dy)
        p, dy = appear(lt, 0.4)
        txt(dr, (W // 2, 850), "Your type", BOLD(56), WHITE, p * 0.85, dy=dy)
        p, dy = appear(lt, 0.6)
        size = 185 if len(d["persona"]) <= 10 else 130
        txt(dr, (W // 2, 1060), d["persona"], BOLD(size), WHITE, p, dy=dy)
        p, dy = appear(lt, 1.2)
        txt(dr, (W // 2, 1290), f"Your peak hour: {d['peak']}", REG(58), WHITE, p * 0.85, dy=dy)
        p, dy = appear(lt, 1.6)
        txt(dr, (W // 2, 1400), d["persona_blurb"], REG(46), WHITE, p * 0.7, dy=dy)

    def cover(ov, p, lt):
        x0, y0, S = 162, 106, 755
        tile = Image.new("RGBA", (S, S), (12, 12, 14, 255))
        halo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        cx, cy = S // 2, 285
        for rad, al in [(360, 0.05), (290, 0.06), (225, 0.08), (165, 0.11)]:
            hd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(217, 119, 87, int(255 * al)))
        tile = Image.alpha_composite(tile, halo)
        mascot(tile, cx, cy + 10, 22, ORANGE, 1.0, lt)
        tile.alpha_composite(logo("orange", 74), (46, 46))
        td = ImageDraw.Draw(tile)
        td.text((60, S - 128), f"{fmt_int(d['messages'])} messages  ·  {d['streak']}-day streak", font=REG(32),
                fill=(190, 190, 195, 255), anchor="lm")
        td.text((60, S - 60), d["persona"], font=BOLD(54), fill=(255, 255, 255, 255), anchor="lm")
        if p < 1:
            tile.putalpha(tile.getchannel("A").point(lambda v: int(v * p)))
        ov.alpha_composite(tile, (x0, y0))

    def s_final(ov, dr, lt):
        p = ease(lt / 0.6)
        cover(ov, p, lt)

        def col(x, title, rows, delay):
            pp, dy = appear(lt, delay)
            txt(dr, (x, 1103), title, REG(30), PEACH, pp, anchor="lm", dy=dy)
            for i, t in enumerate(rows):
                y = 1168 + 56 * i
                txt(dr, (x, y), str(i + 1), BOLD(38), PEACH, pp, anchor="lm", dy=dy)
                txt(dr, (x + 40, y), t, BOLD(38), PEACH, pp, anchor="lm", dy=dy)
        col(80, "Top Tools", [n[:14] for n, _ in d["tools"]], 0.35)
        col(565, "Busiest Days", d["top_days"], 0.5)
        pp, dy = appear(lt, 0.85)
        txt(dr, (80, 1523), "Total Tokens", REG(30), PEACH, pp, anchor="lm", dy=dy)
        txt(dr, (80, 1600), fmt_big(d["tokens"]), BOLD(66), PEACH, pp, anchor="lm", dy=dy)
        txt(dr, (565, 1523), "Top Model", REG(30), PEACH, pp, anchor="lm", dy=dy)
        txt(dr, (565, 1600), d["model"], BOLD(66), PEACH, pp, anchor="lm", dy=dy)
        if d["top_model_eff"]:
            txt(dr, (565, 1658), f"mostly {d['top_model_eff']} effort", REG(30), PEACH, pp * 0.8, anchor="lm", dy=dy)
        pp, dy = appear(lt, 1.2)
        dr.ellipse([68, 1784, 172, 1888], fill=rgba(ORANGE, pp))
        put_logo(ov, "dark", 120, 1836, 62, pp)
        txt(dr, (1015, 1836), "CLAUDE CODE WRAPPED", BOLD(46), PEACH, pp, anchor="rm")

    FUN = dict(intro=s_intro, msg=s_msg, tok=s_tok, streak=s_streak, tool=s_tool, models=s_models, owl=s_owl, final=s_final)

    def frame(i):
        t = min(i / FPS, DUR - 1e-3)
        idx = next(k for k, (s, e, *_r) in enumerate(SC) if s <= t < e)
        s, e, name, base = SC[idx]
        lt = t - s
        bg = (holo_bg(t) if name == "final" else make_bg(t, base)).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        FUN[name](ov, dr, lt)
        if name != "final":
            ex = min(1.0, max(0.0, (e - t) / 0.25))
            if ex < 1.0:
                ov.putalpha(ov.getchannel("A").point(lambda v: int(v * ex)))
        out = Image.alpha_composite(bg, ov)
        if show_bars[0]:
            bo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            bars(ImageDraw.Draw(bo), t)
            out = Image.alpha_composite(out, bo)
        if name != "intro" and lt < 0.18:
            pb = SC[idx - 1]
            prev = (holo_bg(t) if pb[2] == "final" else make_bg(t, pb[3])).convert("RGBA")
            out = Image.blend(prev, out, ease(lt / 0.18))
        return out.convert("RGB")

    out_dir.mkdir(parents=True, exist_ok=True)
    tag = f"claude-wrapped-{d['year']}"
    silent = out_dir / f".{tag}-silent.mp4"
    final_png = out_dir / f"{tag}-card.png"
    video = out_dir / f"{tag}.mp4"

    if still is not None:  # developer preview: one frame, no video
        png = out_dir / f"still-{still}.png"
        frame(int(still * FPS)).save(png)
        return png, png
    show_bars[0] = False
    frame(N - 1).save(final_png)
    show_bars[0] = True

    p = subprocess.Popen([ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17",
                          "-preset", "medium", str(silent)], stdin=subprocess.PIPE)
    for i in range(N):
        p.stdin.write(frame(i).tobytes())
        if i % 90 == 0:
            print(f"  rendering {int(100 * i / N)}%", flush=True)
    p.stdin.close()
    p.wait()

    if with_audio:
        a = ASSETS / "audio"
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", str(silent), "-i", str(a / "bed.mp3"),
               "-i", str(a / "vo_intro.mp3"), "-i", str(a / "vo_tools.mp3"), "-i", str(a / "vo_wrap.mp3"),
               "-filter_complex",
               "[1:a]volume=0.5[m];[2:a]adelay=350|350,volume=1.5[v1];[3:a]adelay=11550|11550,volume=1.5[v2];"
               "[4:a]adelay=21200|21200,volume=1.5[v3];[m][v1][v2][v3]amix=inputs=4:duration=longest:normalize=0,"
               "alimiter=limit=0.95[a]",
               "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(DUR),
               "-movflags", "+faststart", str(video)]
        subprocess.check_call(cmd)
        silent.unlink()
    else:
        silent.replace(video)
    return video, final_png


# ----------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description="Claude Code Wrapped video generator")
    ap.add_argument("year", nargs="?", type=int, default=date.today().year)
    ap.add_argument("--out", type=Path, default=Path.home() / "Claude-Wrapped")
    ap.add_argument("--demo", action="store_true", help="use bundled sample numbers instead of your history")
    ap.add_argument("--stats-only", action="store_true", help="print the numbers that would be used and exit")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--still", type=float, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    bootstrap()
    stats = dict(DEMO) if args.demo else load_stats(args.year)
    if not args.demo:
        print("Reading model usage...", file=sys.stderr, flush=True)
        stats["models"] = model_stats(args.year)
    if args.demo:
        stats["year"] = args.year
    d = derive(stats)
    if args.stats_only:
        print(json.dumps({k: v for k, v in d.items()}, indent=2, default=str))
        return
    video, card = render(d, args.out, with_audio=not args.no_audio, still=args.still)
    print(f"VIDEO={video}")
    print(f"CARD={card}")


if __name__ == "__main__":
    main()
