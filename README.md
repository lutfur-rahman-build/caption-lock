# CaptionLock

**AI video garbles your language. CaptionLock doesn't.**

![AI video model garbling Bengali, Hindi and Urdu captions vs CaptionLock rendering them exactly](assets/demo.png)

SRT in → pixel-perfect burned captions out, in your native script.
Local, free, no API key, no watermark, no upload.

```bash
git clone https://github.com/lutfur-rahman-build/caption-lock.git
cd caption-lock
python3 captionlock.py demo        # 6s Bengali + Hindi + English demo MP4
```

## The problem

Veo, Flow, Kling, Runway — every AI video model draws text *inside the
picture*, and it comes out garbled. In Bengali, Hindi, Urdu, Arabic, Tamil…
it's worse: conjuncts break apart, matras detach, RTL order flips, or you get
□□□ boxes. Regenerating costs credits and still doesn't fix it.

The fix is old and boring and exact: **never let the model draw your words.**
Keep the text in an SRT, validate it for your script, and burn it in with a
real text engine (libass) using a font that actually shapes your language.

That's CaptionLock. One file, Python stdlib only. ffmpeg only for burning.

## Use it on your video

```bash
# 1. Check your captions before they embarrass you
python3 captionlock.py check captions.srt
# 3 cues · script: Bengali · font: Noto Sans Bengali
# ✓ clean

# 2. Fix lines that are too long / too fast for vertical video
python3 captionlock.py fix captions.srt -o captions.fixed.srt

# 3. Burn them into any MP4 (AI-generated or filmed)
python3 captionlock.py burn video.mp4 captions.srt -o out.mp4
```

No video yet? Export a styled `.ass` and drop it into CapCut / Premiere /
DaVinci / Remotion:

```bash
python3 captionlock.py ass captions.srt -o captions.ass
```

## What it actually does

- **Script detection** — Bengali, Devanagari, Arabic/Urdu (RTL), Tamil,
  Telugu, Kannada, Malayalam, Gujarati, Gurmukhi, Thai, Latin. Picks the
  Noto font that shapes that script correctly.
- **Grapheme-aware wrapping** — line length is counted in grapheme clusters,
  not code points, so ক্ষ / क्ष / conjuncts are never split and a "28-char"
  line means 28 *visible* characters.
- **Doctor checks** — �/□ already-destroyed text, overlapping cues, cues too
  fast to read (>20 chars/sec), too short, too long, needs >2 lines.
- **Safe-zone styling** — captions sit above the bottom 20% where
  Shorts/Reels/TikTok put their UI. Pill background, bold, readable on mute.
- **Exact text** — your words are never rewritten, translated, or
  transliterated. What you typed is what renders. That's the whole point.

## Why not just use…

| | CaptionLock | AI video model text | Auto-caption SaaS | Generic shorts generators |
|---|---|---|---|---|
| Bengali/Hindi/Urdu exact | ✅ | ❌ garbled | ⚠️ often wrong script | ⚠️ English-first |
| Your exact words kept | ✅ | ❌ | ❌ re-transcribes | ❌ |
| API key / credits | none | credits per retry | subscription | often required |
| Upload your video | never | yes | yes | sometimes |
| Install | 1 file, stdlib | — | — | Docker / 1 GB+ |

## For AI agents

There's a ready-made skill in [`skills/captionlock/SKILL.md`](skills/captionlock/SKILL.md)
for Claude Code, Codex, Muse, Cursor and anything that reads `SKILL.md`:
it teaches your agent the one rule — *never prompt a video model to render
text; generate the picture silent, then CaptionLock the words on.*

## Requirements

- Python 3.9+ (nothing to `pip install`)
- ffmpeg with libass — only for `burn` / `demo`
  (`brew install ffmpeg` · `sudo apt install ffmpeg` · Windows: ffmpeg.org)
- A font for your script (Noto family recommended; `--font` to override)

## Honest limits

- CaptionLock does not transcribe speech and does not generate video.
  Bring your own SRT (from your script, Whisper, or your editor).
- Mixed-script files use the dominant script's font; libass falls back for
  the rest. Per-cue fonts are on the roadmap.
- Grapheme clustering is an approximation of UAX #29 tuned for Indic
  conjuncts — file an issue with a failing word and it gets fixed.

## Roadmap

- [ ] Per-cue font selection for code-switched captions (Hinglish, Banglish)
- [ ] Word-by-word karaoke highlight from word timings
- [ ] Thumbnail text mode — same exact-text engine, 1280×720
- [ ] `pip install captionlock` + Windows one-click build

## Contributing

Issues with a real failing SRT are gold — especially from scripts I don't
read. See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
