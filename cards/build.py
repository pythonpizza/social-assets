#!/usr/bin/env python3
"""Render and check Hamburg Python Pizza speaker cards.

  python3 cards/build.py                  render + check every speaker in cards/speakers.json
  python3 cards/build.py --only <slug>    just one (slug = photo file name without extension, e.g. nico-martin)
  python3 cards/build.py test             render the fixtures in cards/tests, check them and
                                          compare with the golden images (needs Pillow)
  python3 cards/build.py test --update-golden   accept the current rendering as the new golden

The card is fully determined by speakers.json + speaker-card.html + the photo. Nothing is
adjusted by hand. Exit code is 1 when a check fails.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TEMPLATE = HERE / "speaker-card.html"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHROME_FLAGS = [
    "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
    "--font-render-hinting=none", "--disable-lcd-text", "--window-size=1200,1200",
    "--virtual-time-budget=4000",
]
BADGES = ("Keynote speaker", "Speaker")
SPEAKER_KEYS = {"photo", "name", "role", "affiliation", "badge", "talk"}

# name -> (passes?, message). m = layout metrics from the template, s = speaker entry.
CHECKS = {
    "fields": lambda m, s: (not (set(s) - SPEAKER_KEYS) and bool(s.get("name")),
                            f"unknown or missing fields: {sorted(set(s) - SPEAKER_KEYS) or 'name'}"),
    "badge": lambda m, s: (s.get("badge", "Speaker") in BADGES, f"badge must be one of {BADGES}"),
    "fonts": lambda m, s: (m["fontsOk"], "brand fonts did not load"),
    "photo-loads": lambda m, s: (m["photoOk"], "photo did not load"),
    "photo-square": lambda m, s: (abs(m["photoWidth"] - m["photoHeight"]) <= 2,
                                  f"photo is {m['photoWidth']}x{m['photoHeight']}, must be square"),
    "photo-size": lambda m, s: (m["photoWidth"] >= 480, f"photo is {m['photoWidth']}px wide, minimum 480"),
    "text-fits": lambda m, s: (not m["textOverflows"], "name/role/affiliation/talk do not fit next to the photo"),
    "name-size": lambda m, s: (m["nameSize"] >= 52, f"name shrank to {m['nameSize']}px (minimum 52): shorten the other lines"),
    "talk-lines": lambda m, s: (m["talkLines"] <= 3, f"talk title takes {m['talkLines']} lines, maximum 3"),
    "wave-clearance": lambda m, s: (m["waveClearance"] >= 16, f"text is {m['waveClearance']}px from the wave, minimum 16"),
}
WARNINGS = {
    "photo-soft": lambda m, s: (m["photoWidth"] >= 960, f"photo is {m['photoWidth']}px wide; 960+ looks sharper"),
}


def chrome(*args):
    """Run headless Chrome in a throwaway profile and return its stdout; retry once if it hangs.

    Output goes to a file, not a pipe: Chrome's helper processes keep pipes open and block the caller.
    """
    for attempt in (1, 2):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            stdout = Path(tmp) / "stdout"
            try:
                with stdout.open("w") as out:
                    subprocess.run(
                        [CHROME, *CHROME_FLAGS, f"--user-data-dir={tmp}/profile", "--no-first-run", *args],
                        stdout=out, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=40,
                    )
                return stdout.read_text()
            except subprocess.TimeoutExpired:
                if attempt == 2:
                    return ""


def card_url(speaker, event):
    params = {k: speaker.get(k, "") for k in ("photo", "name", "role", "affiliation", "talk")}
    params["badge"] = speaker.get("badge", "Speaker")
    params["date"] = event["date"]
    params["venue"] = event["venue"]
    return f"{TEMPLATE.as_uri()}?{urlencode(params)}"


def slug(speaker):
    return Path(speaker["photo"]).stem


def render(speaker, event, out):
    """Render one card to `out`; return the names of failed checks and warnings."""
    url = card_url(speaker, event)
    out.parent.mkdir(parents=True, exist_ok=True)
    chrome(f"--screenshot={out}", url)
    dom = chrome("--dump-dom", url)
    found = re.search(r'<script type="application/json" id="metrics">(.*?)</script>', dom, re.S)
    if not out.exists() or not found:
        return {"render": "Chrome did not produce the card (is Google Chrome installed? set CHROME=...)"}, {}
    metrics = json.loads(found.group(1))
    failed = {n: msg for n, check in CHECKS.items() for ok, msg in [check(metrics, speaker)] if not ok}
    warned = {n: msg for n, check in WARNINGS.items() for ok, msg in [check(metrics, speaker)] if not ok}
    return failed, warned


def report(label, failed, warned):
    print(f"{'FAIL' if failed else 'ok  '}  {label}")
    for name, msg in failed.items():
        print(f"        ✗ {name}: {msg}")
    for name, msg in warned.items():
        print(f"        ! {name}: {msg}")


def build(only):
    data = json.loads((HERE / "speakers.json").read_text())
    event = data["event"]
    speakers = [s for s in data["speakers"] if not only or slug(s) == only]
    if not speakers:
        sys.exit(f"no speaker with slug {only!r} in speakers.json")
    bad = 0
    for speaker in speakers:
        out = REPO / "speaker_cards" / event["year"] / f"social-speaker-card-{slug(speaker)}.png"
        failed, warned = render(speaker, event, out)
        report(str(out.relative_to(REPO)), failed, warned)
        bad += bool(failed)
    return bad


def image_diff(a, b):
    """Share of pixels (0..1) that clearly differ between two PNGs."""
    from PIL import Image, ImageChops
    ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    if ia.size != ib.size:
        return 1.0
    diff = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v > 32 else 0)
    return diff.histogram()[255] / (ia.width * ia.height)


def test(update_golden):
    tests = HERE / "tests"
    data = json.loads((tests / "fixtures.json").read_text())
    golden = tests / "golden"
    golden.mkdir(exist_ok=True)
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for case in data["cases"]:
            out = Path(tmp) / f"{case['id']}.png"
            failed, _ = render(case["speaker"], data["event"], out)
            problems = {}
            expected = set(case.get("expect_fail", []))
            if set(failed) != expected:
                problems["checks"] = f"failed checks {sorted(failed)}, expected {sorted(expected)}"
            ref = golden / f"{case['id']}.png"
            if update_golden:
                ref.write_bytes(out.read_bytes())
            elif not ref.exists():
                problems["golden"] = "no golden image; run with --update-golden"
            else:
                share = image_diff(out, ref)
                if share > 0.005:
                    keep = tests / "failed" / f"{case['id']}.png"
                    keep.parent.mkdir(exist_ok=True)
                    keep.write_bytes(out.read_bytes())
                    problems["golden"] = f"{share:.1%} of pixels differ from golden; new render kept at {keep.relative_to(REPO)}"
            report(f"test {case['id']}", problems, {})
            bad += bool(problems)
    if update_golden:
        print("golden images updated")
    return bad


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", nargs="?", choices=["test"])
    parser.add_argument("--only")
    parser.add_argument("--update-golden", action="store_true")
    args = parser.parse_args()
    failures = test(args.update_golden) if args.command == "test" else build(args.only)
    sys.exit(1 if failures else 0)
