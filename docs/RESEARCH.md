# Why CaptionLock — the gap research

Researched 2026-12-07 before writing code. Decision rule: don't build another
generic "AI shorts factory" — build the painful wedge nobody owns.

## What the market already has (crowded)

- **Generic faceless-shorts generators** are saturated: OpenShorts
  (10k+ stars, OpusClip alternative), Automated-Video-Generator,
  claude-faceless-shorts-creator, AI Shorts Studio, Content Factory.
  They compete on stock footage, TTS and templates — English-first.
- **Agent skills for captions** exist (video-editor-skills, caption-video)
  but target English talking-head footage in DaVinci Resolve.

## The unowned pain

1. **AI video models garble in-picture text in every script**, and guides for
   Hindi/Urdu/Arabic/Bengali cartoons say the same thing: keep words out of
   the prompt, add text afterwards in an editor.
   <https://gencartoon.com/blog/ai-cartoon-in-hindi-and-other-languages>
2. **South Asian scripts break auto-captions in specific ways** — Bengali
   conjuncts unjoin without a shaping font, Urdu needs RTL + UTF-8, Hindi/
   Urdu get confused by language detectors, line length is miscounted in
   code units.
   <https://autocaption.app/south-asian-language-subtitles>
   <https://medium.com/@chakrabortysumitava/hindi-arabic-and-thai-captions-why-ai-clippers-get-them-wrong-ee2924b8509f>
3. **Veo's garbled-subtitle problem is documented and unfixed by a caption
   file** — the stray text is baked into pixels; the only cure is adding
   real captions afterwards.
   <https://capsai.co/blogs/veo-3-gibberish-subtitles>
4. **The audience is enormous and native-language-first**: regional-language
   viewing dominates Indian YouTube; Bengali watch time was already growing
   100%+ YoY years ago, and top Bengali Shorts channels have tens of millions
   of subscribers.
   <https://www.moneycontrol.com/news/business/youtube-seeing-growth-in-regional-language-video-consumption-4544771.html/amp>

## The wedge

Nobody ships: *SRT in → exact native-script burned captions out, local,
zero-dependency, grapheme-aware, safe-zone styled, agent-ready.*
That's a 5-second demo (garbled vs exact, side by side), a one-command try,
and a user who feels the pain every single upload.

## Why repos like this spread

Analyses of 0→10k-star repos keep finding the same pattern: README sells it
in under 7 seconds (one line + visual proof + install command), it removes a
pain instead of adding a feature, and it can be tried in under 5 minutes.
CaptionLock is shaped to that: visual first screen, `python3 captionlock.py
demo`, no account, no key.
<https://dev.to/0012303/i-analyzed-50-github-repos-that-went-from-0-to-10k-stars-here-are-the-7-patterns-54o1>

No repo can be guaranteed to go viral. This one maximises the odds:
real pain × huge underserved audience × instant visual proof × zero friction.
