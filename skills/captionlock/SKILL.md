---
name: captionlock
description: Burn pixel-perfect native-script captions (Bengali, Hindi, Urdu, Arabic, Tamil, …) into a video from an SRT. Use whenever a video needs on-screen text in a non-Latin script, or after generating AI video (Veo/Flow/Kling/Runway) that must carry words.
---

# CaptionLock

**Iron rule: never prompt a video model to render text.** Models garble
in-picture words in every script, worst in Bengali/Hindi/Urdu/Arabic.
Generate the picture without text, then burn the exact words on locally.

## Workflow
1. Get the exact caption text as an `.srt` (from the script or Whisper).
   Never rewrite, translate, or transliterate the user's words.
2. `python3 captionlock.py check captions.srt` — fix every error it reports.
3. `python3 captionlock.py burn video.mp4 captions.srt -o out.mp4`
4. Extract one frame per script and eyeball it before delivering:
   `ffmpeg -ss <t> -i out.mp4 -frames:v 1 frame.png`
   A garbled or □□□ frame is a failed run, not a style choice.

## Rules
- Captions sit above the bottom 20% (Shorts/Reels UI). CaptionLock's ASS
  style already does this — don't override it without a reason.
- If `check` reports �/□, the text was destroyed upstream (encoding/font).
  Go back to the source text; do not guess the missing characters.
- No API key, no upload: everything runs on the user's machine.
