#!/usr/bin/env python3
"""
CaptionLock — AI video garbles your language. CaptionLock doesn't.

Zero-dependency CLI (Python 3.9+ stdlib only; ffmpeg only for `burn`/`demo`).

  python3 captionlock.py check  captions.srt
  python3 captionlock.py fix    captions.srt -o captions.fixed.srt
  python3 captionlock.py ass    captions.srt -o captions.ass
  python3 captionlock.py burn   video.mp4 captions.srt -o out.mp4
  python3 captionlock.py demo

The idea: never let a video model draw your words. Keep the exact text in an
SRT, validate it for your script, then burn it in with a real text engine
(libass) and a font that actually shapes your language.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

__version__ = "0.1.0"

# ---------------------------------------------------------------- scripts ---
# (name, [(lo, hi), ...], font that shapes it correctly, rtl?)
SCRIPTS = {
    "bengali":    ("Bengali",    [(0x0980, 0x09FF)], "Noto Sans Bengali", False),
    "devanagari": ("Devanagari", [(0x0900, 0x097F)], "Noto Sans Devanagari", False),
    "arabic":     ("Arabic/Urdu",[(0x0600, 0x06FF), (0x0750, 0x077F),
                                   (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)],
                   "Noto Nastaliq Urdu", True),
    "tamil":      ("Tamil",      [(0x0B80, 0x0BFF)], "Noto Sans Tamil", False),
    "telugu":     ("Telugu",     [(0x0C00, 0x0C7F)], "Noto Sans Telugu", False),
    "kannada":    ("Kannada",    [(0x0C80, 0x0CFF)], "Noto Sans Kannada", False),
    "malayalam":  ("Malayalam",  [(0x0D00, 0x0D7F)], "Noto Sans Malayalam", False),
    "gujarati":   ("Gujarati",   [(0x0A80, 0x0AFF)], "Noto Sans Gujarati", False),
    "gurmukhi":   ("Gurmukhi",   [(0x0A00, 0x0A7F)], "Noto Sans Gurmukhi", False),
    "thai":       ("Thai",       [(0x0E00, 0x0E7F)], "Noto Sans Thai", False),
    "latin":      ("Latin",      [(0x0041, 0x005A), (0x0061, 0x007A),
                                   (0x00C0, 0x024F)], "Inter", False),
}
LANG_TO_SCRIPT = {
    "bn": "bengali", "as": "bengali", "hi": "devanagari", "mr": "devanagari",
    "ne": "devanagari", "ur": "arabic", "ar": "arabic", "fa": "arabic",
    "ps": "arabic", "ta": "tamil", "te": "telugu", "kn": "kannada",
    "ml": "malayalam", "gu": "gujarati", "pa": "gurmukhi", "th": "thai",
    "en": "latin",
}
VIRAMAS = {"्", "্", "্য", "्य", "്", "್", "్", "்", "్", "্"} | {
    chr(c) for c in (0x094D, 0x09CD, 0x0ACD, 0x0BCD, 0x0C4D, 0x0CCD,
                     0x0D4D, 0x0A4D, 0x0E4E)
}
ZWJ, ZWNJ = "‍", "‌"


def script_of(text: str) -> str:
    """Dominant script in `text` (digits/punctuation/space don't vote)."""
    counts: dict[str, int] = {}
    for ch in text:
        cp = ord(ch)
        for key, (_, ranges, _, _) in SCRIPTS.items():
            if any(lo <= cp <= hi for lo, hi in ranges):
                counts[key] = counts.get(key, 0) + 1
                break
    return max(counts, key=counts.get) if counts else "latin"


def graphemes(text: str) -> list[str]:
    """Approximate grapheme clusters — never split a conjunct or a matra.

    A cluster continues while the next char is a combining mark, follows a
    virama (conjunct), or is joined by ZWJ. This is the unit line-length and
    wrapping must use; code-point counts lie for Indic scripts.
    """
    clusters: list[str] = []
    for ch in text:
        if not clusters:
            clusters.append(ch)
            continue
        prev = clusters[-1][-1]
        join = (
            unicodedata.category(ch) in ("Mn", "Mc", "Me")
            or prev in VIRAMAS
            or prev == ZWJ
            or ch in (ZWJ, ZWNJ)
        )
        if join:
            clusters[-1] += ch
        else:
            clusters.append(ch)
    return clusters


def glen(text: str) -> int:
    return len([g for g in graphemes(text) if not g.isspace()])


def wrap(text: str, max_chars: int) -> list[str]:
    """Word-wrap by grapheme count. Words are never split mid-cluster."""
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and glen(trial) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines or [""]


# ------------------------------------------------------------------- SRT ----
@dataclass
class Cue:
    start: float
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


_TS = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})"
)


def _ts(h, m, s, ms) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_srt(raw: str) -> list[Cue]:
    cues = []
    for block in re.split(r"\n\s*\n", raw.replace("\r\n", "\n").strip()):
        lines = [ln for ln in block.split("\n")]
        for i, ln in enumerate(lines):
            m = _TS.search(ln)
            if m:
                text = " ".join(x.strip() for x in lines[i + 1:] if x.strip())
                text = re.sub(r"<[^>]+>", "", text)  # strip SRT html tags
                cues.append(Cue(_ts(*m.groups()[:4]), _ts(*m.groups()[4:]), text))
                break
    return cues


def fmt_srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fmt_ass_time(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_srt(cues: list[Cue]) -> str:
    out = []
    for i, c in enumerate(cues, 1):
        out.append(f"{i}\n{fmt_srt_time(c.start)} --> {fmt_srt_time(c.end)}\n{c.text}\n")
    return "\n".join(out)


# ----------------------------------------------------------------- check ----
@dataclass
class Issue:
    cue: int
    level: str  # error | warn
    msg: str


def check(cues: list[Cue], max_chars: int = 28, max_cps: float = 20.0) -> list[Issue]:
    issues: list[Issue] = []
    prev_end = None
    for i, c in enumerate(cues, 1):
        if not c.text:
            issues.append(Issue(i, "error", "empty cue"))
            continue
        if "�" in c.text or "□" in c.text:
            issues.append(Issue(i, "error",
                "contains �/□ — encoding or font already destroyed this text"))
        if c.duration < 0.8:
            issues.append(Issue(i, "warn", f"only {c.duration:.2f}s on screen — too fast to read"))
        if c.duration > 7:
            issues.append(Issue(i, "warn", f"{c.duration:.1f}s on screen — split it"))
        if prev_end is not None and c.start < prev_end:
            issues.append(Issue(i, "error", "overlaps the previous cue"))
        prev_end = c.end
        lines = wrap(c.text, max_chars)
        if len(lines) > 2:
            issues.append(Issue(i, "warn",
                f"needs {len(lines)} lines at {max_chars} chars — `fix` will split it"))
        if c.duration > 0 and glen(c.text) / c.duration > max_cps:
            issues.append(Issue(i, "warn",
                f"{glen(c.text)/c.duration:.0f} chars/sec — viewers can't keep up "
                f"(aim ≤{max_cps:.0f})"))
    return issues


def fix(cues: list[Cue], max_chars: int = 28) -> list[Cue]:
    """Split over-long cues into ≤2-line cues, time shared by length."""
    out: list[Cue] = []
    for c in cues:
        lines = wrap(c.text, max_chars)
        if len(lines) <= 2:
            out.append(Cue(c.start, c.end, "\n".join(lines)))
            continue
        chunks = [" ".join(lines[i:i + 2]) for i in range(0, len(lines), 2)]
        weights = [max(1, glen(x)) for x in chunks]
        total = sum(weights)
        t = c.start
        for chunk, w in zip(chunks, weights):
            dur = c.duration * w / total
            out.append(Cue(t, t + dur, "\n".join(wrap(chunk, max_chars))))
            t += dur
    return out


# ------------------------------------------------------------------- ASS ----
def write_ass(cues: list[Cue], width: int = 1080, height: int = 1920,
              font: str | None = None, font_size: int | None = None) -> str:
    script = script_of(" ".join(c.text for c in cues))
    name, _, default_font, rtl = SCRIPTS[script]
    font = font or default_font
    font_size = font_size or max(28, round(height * 0.032))  # ~61 @1920
    # Keep captions out of the bottom 20% (Shorts/Reels UI lives there).
    margin_v = round(height * 0.20)
    header = f"""[Script Info]
Title: CaptionLock ({name})
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CaptionLock,{font},{font_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,-1,0,0,0,100,100,0,0,3,6,0,2,{round(width*0.06)},{round(width*0.06)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for c in cues:
        text = c.text.replace("\n", "\\N").replace("{", "(").replace("}", ")")
        if rtl:
            text = "‪" + text + "‬"  # LRE..PDF keeps RTL order in libass
        events.append(
            f"Dialogue: 0,{fmt_ass_time(c.start)},{fmt_ass_time(c.end)},"
            f"CaptionLock,,0,0,0,,{text}"
        )
    return header + "\n".join(events) + "\n"


# ------------------------------------------------------------------ burn ----
def burn(video: Path, cues: list[Cue], out: Path, width=1080, height=1920) -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg not found — install it, or use `ass` and burn in your editor.")
    ass_path = out.with_suffix(".ass")
    ass_path.write_text(write_ass(fix(cues), width, height), encoding="utf-8")
    escaped = str(ass_path.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    cmd = ["ffmpeg", "-y", "-i", str(video), "-vf", f"ass='{escaped}'",
           "-c:a", "copy", str(out)]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


DEMO_CUES = [
    Cue(0.0, 2.0, "এআই ভিডিও আপনার ভাষা নষ্ট করে দেয়"),
    Cue(2.0, 4.0, "AI वीडियो आपकी भाषा बिगाड़ देता है"),
    Cue(4.0, 6.0, "CaptionLock doesn't. Exact text, every time."),
]


def demo(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    srt = out_dir / "demo.srt"
    srt.write_text(write_srt(DEMO_CUES), encoding="utf-8")
    print(f"wrote {srt}")
    for issue in check(DEMO_CUES):
        print(f"  cue {issue.cue}: {issue.level}: {issue.msg}")
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found — demo.srt/ASS only. Install ffmpeg for the MP4.")
        (out_dir / "demo.ass").write_text(write_ass(fix(DEMO_CUES), 540, 960),
                                          encoding="utf-8")
        return
    ass = out_dir / "demo.ass"
    ass.write_text(write_ass(fix(DEMO_CUES), 540, 960), encoding="utf-8")
    mp4 = out_dir / "demo.mp4"
    escaped = str(ass.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    cmd = ["ffmpeg", "-y", "-f", "lavfi",
           "-i", "gradients=s=540x960:c0=0x020617:c1=0x0B2A6B:c2=0x0B5CFF:"
                 "c3=0x020617:speed=0.02:d=6:r=30",
           "-vf", f"ass='{escaped}'", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           str(mp4)]
    subprocess.run(cmd, check=True, capture_output=True)
    print(f"wrote {mp4}  (540x960 preview — burn uses 1080x1920 by default)")


# ------------------------------------------------------------------- CLI ----
def load(path: str) -> list[Cue]:
    cues = parse_srt(Path(path).read_text(encoding="utf-8-sig"))
    if not cues:
        sys.exit(f"no cues found in {path} — is it a valid .srt?")
    return cues


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="captionlock", description=__doc__.split("\n")[2])
    p.add_argument("--version", action="version", version=f"captionlock {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name, help_ in [("check", "report script/timing problems"),
                        ("fix", "split + wrap cues for vertical video"),
                        ("ass", "export styled .ass (correct font, safe zone)")]:
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("srt")
        sp.add_argument("--max-chars", type=int, default=28)
        if name != "check":
            sp.add_argument("-o", "--out")
        if name == "ass":
            sp.add_argument("--width", type=int, default=1080)
            sp.add_argument("--height", type=int, default=1920)
            sp.add_argument("--font")

    sp = sub.add_parser("burn", help="burn captions into a video (ffmpeg/libass)")
    sp.add_argument("video"); sp.add_argument("srt")
    sp.add_argument("-o", "--out", default="out.mp4")
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("--height", type=int, default=1920)

    sp = sub.add_parser("demo", help="make a 6s multilingual demo")
    sp.add_argument("-o", "--out", default="demo-out")

    a = p.parse_args(argv)

    if a.cmd == "demo":
        demo(Path(a.out)); return 0
    if a.cmd == "burn":
        burn(Path(a.video), load(a.srt), Path(a.out), a.width, a.height)
        print(f"wrote {a.out}"); return 0

    cues = load(a.srt)
    script = script_of(" ".join(c.text for c in cues))
    name, _, font, rtl = SCRIPTS[script]
    print(f"{len(cues)} cues · script: {name}{' (RTL)' if rtl else ''} · font: {font}")

    if a.cmd == "check":
        issues = check(cues, a.max_chars)
        for i in issues:
            print(f"  cue {i.cue}: {i.level}: {i.msg}")
        print("✓ clean" if not issues else f"{len(issues)} issue(s) — run `fix`")
        return 1 if any(i.level == "error" for i in issues) else 0
    if a.cmd == "fix":
        fixed = fix(cues, a.max_chars)
        out = a.out or a.srt.replace(".srt", ".fixed.srt")
        Path(out).write_text(write_srt(fixed), encoding="utf-8")
        print(f"{len(cues)} → {len(fixed)} cues · wrote {out}"); return 0
    if a.cmd == "ass":
        out = a.out or a.srt.replace(".srt", ".ass")
        Path(out).write_text(
            write_ass(fix(cues, a.max_chars), a.width, a.height, a.font),
            encoding="utf-8")
        print(f"wrote {out}"); return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
