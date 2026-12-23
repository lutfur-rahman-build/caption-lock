# Contributing

The most valuable contribution is a **real SRT that CaptionLock gets wrong** —
especially in a script the maintainer doesn't read. Open an issue with the
file, what you expected, and a screenshot of what rendered.

```bash
python3 -m pytest tests -q     # or run the test functions directly
python3 captionlock.py demo    # smoke test (needs ffmpeg for the MP4)
```

Keep it zero-dependency: stdlib only in `captionlock.py`. ffmpeg/libass is
the only external tool, and only for `burn`/`demo`.
