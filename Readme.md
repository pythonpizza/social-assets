# Social assets used for organizing

## Speaker cards

Generated, not hand-made: `cards/speakers.json` + a photo in `cards/photos` + the template `cards/speaker-card.html`.

```bash
python3 cards/build.py        # render and check all cards into speaker_cards/<year>/
python3 cards/build.py test   # regression test of the template against cards/tests/golden
```

Needs Google Chrome and Python 3 (Pillow for `test`). How to add a speaker or change the design: `.claude/skills/social-cards/SKILL.md`. Older editions (`speaker_cards/2023`, `.psd`/`.afphoto`) were made by hand.

## Sponsor cards

## Banners
