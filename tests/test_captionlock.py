import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from captionlock import Cue, check, fix, glen, graphemes, parse_srt, script_of, wrap, write_ass, write_srt

BN = "এআই ভিডিও আপনার ভাষা নষ্ট করে দেয়"
HI = "AI वीडियो आपकी भाषा बिगाड़ देता है"
UR = "اے آئی ویڈیو آپ کی زبان خراب کر دیتی ہے"


def test_script_detection():
    assert script_of(BN) == "bengali"
    assert script_of(HI) == "devanagari"
    assert script_of(UR) == "arabic"
    assert script_of("hello world") == "latin"


def test_graphemes_never_split_conjunct():
    # ক্ষ = ক + ্ + ষ is one cluster, three code points
    assert graphemes("ক্ষ") == ["ক্ষ"]
    assert glen("ক্ষ") == 1
    assert glen("hello") == 5


def test_wrap_respects_grapheme_limit():
    lines = wrap(BN + " " + BN, 20)
    assert all(glen(line) <= 20 or len(line.split()) == 1 for line in lines)


def test_srt_roundtrip():
    cues = [Cue(0.0, 2.5, BN), Cue(2.5, 5.0, HI)]
    assert parse_srt(write_srt(cues)) == cues


def test_fix_splits_long_cue_and_keeps_time():
    cues = [Cue(0.0, 6.0, " ".join([BN] * 3))]
    fixed = fix(cues, max_chars=20)
    assert len(fixed) > 1
    assert fixed[0].start == 0.0
    assert abs(fixed[-1].end - 6.0) < 0.01
    assert all(len(c.text.split("\n")) <= 2 for c in fixed)


def test_check_catches_garble_and_overlap():
    cues = [Cue(0.0, 2.0, "ভাঙা � টেক্সট"), Cue(1.0, 3.0, "overlap")]
    levels = [i.level for i in check(cues)]
    assert levels.count("error") == 2


def test_ass_picks_script_font_and_safe_zone():
    ass = write_ass([Cue(0, 2, BN)], 1080, 1920)
    assert "Noto Sans Bengali" in ass
    assert ",384,1" in ass  # MarginV = 20% of 1920, above Shorts UI
    assert BN in ass  # exact text, untouched


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for name, fn in tests:
        fn()
        print(f"PASS {name}")
    print(f"{len(tests)}/{len(tests)} tests passed")
