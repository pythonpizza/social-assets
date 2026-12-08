---
name: social-cards
description: Create Hamburg Python Pizza speaker cards (keynote and talk announcements for LinkedIn and other social media). Use when the user wants a speaker card, a keynote card, a social post image, or asks to announce a speaker.
---

# Social cards

A card is fully determined by three things: the speaker's entry in `cards/speakers.json`, their photo, and the template `cards/speaker-card.html`. `cards/build.py` renders every card (1200x1200 PNG, headless Chrome) and checks the layout. Never position, resize or retouch anything by hand, and never render outside `build.py`.

Wording: sessions are **talks** (10 minutes) and **keynotes**. Never write "lightning talk".

## Add or change a speaker

1. **Photo** → `cards/photos/<slug>.jpg`. Slug is the name in kebab-case, ASCII, no titles (`Dr. Paula González Avalos` → `paula-gonzalez-avalos`). Square, face centred, 960x960 or larger (480 is the hard minimum). Don't read from `~/Downloads`; ask the user to copy the file into the repo.

   ```bash
   sips -c <side> <side> in.jpg --out tmp.jpg
   sips -z 960 960 -s format jpeg -s formatOptions 88 tmp.jpg --out cards/photos/<slug>.jpg
   ```

2. **Entry** in `cards/speakers.json`. Take name, affiliation and photo from the website repo (`hamburg.python.pizza`: `src/data/keynotes.ts`, `src/data/schedule.ts`, `public/speakers/`) when the speaker is already there, so card and site match.

   ```json
   {
     "photo": "nico-martin.jpg",
     "name": "Nico Martin",
     "role": "Open Source ML Engineer",
     "affiliation": "🤗 Hugging Face",
     "badge": "Keynote speaker",
     "talk": "Talk title, once known"
   }
   ```

   - `badge`: `Keynote speaker` or `Speaker`. Nothing else.
   - `role`: job title. Use it for keynotes until the talk title is known. Optional.
   - `talk`: talk title, at most 3 lines on the card. Optional.
   - Only these six keys exist. Don't add others.

3. **Build**

   ```bash
   python3 cards/build.py                 # all speakers
   python3 cards/build.py --only <slug>   # one
   ```

   Output: `speaker_cards/<year>/social-speaker-card-<slug>.png` (slug = photo file name, so the name without titles).

4. **If a check fails**, fix the input, not the template:

   | Check | Fix |
   | --- | --- |
   | `photo-loads`, `photo-square`, `photo-size` | Redo the photo (step 1) |
   | `talk-lines`, `text-fits`, `wave-clearance`, `name-size` | Ask the user for a shorter talk title, role or affiliation. Don't shorten it yourself |
   | `badge`, `fields` | Fix the entry |
   | `fonts`, `render` | Environment problem: fonts live in `cards/fonts`; Chrome path can be set with `CHROME=...` |

   `photo-soft` is a warning only: ask for a larger photo if there is time.

5. **Look at the PNG** (Read tool). The checks cover layout; you check what they can't: face not cut off by the circle, right person, spelling.

6. **Hand over**: give the file path and suggest a short post text (name, role, affiliation, talk, tag the speaker, link hamburg.python.pizza). Don't post anything. Commit only if asked: photo, `speakers.json` and the PNG together, one commit per speaker.

## New edition

Change `event` in `cards/speakers.json` (year, date, venue; must match `src/data/generic.ts` in the website repo), empty the `speakers` list and move last year's photos out of `cards/photos` if they are not needed.

## Changing the design

Only when the user asks for a design change.

1. Edit `cards/speaker-card.html`.
2. `python3 cards/build.py test` renders the fixtures in `cards/tests/fixtures.json` and compares them with `cards/tests/golden/`. It should now fail on the golden comparison for the cases you meant to change, and only those. Differing renders are kept in `cards/tests/failed/`.
3. Show the user the new renders. Once they approve: `python3 cards/build.py test --update-golden`, then `python3 cards/build.py` to re-render all real cards.
4. New layout rule → add a check to `CHECKS` in `build.py` and a `bad-...` fixture with `expect_fail` that proves the check catches it.

Design facts:

- Brand: red `#e63b2e`, yellow `#ffc23d`, cream `#fbf6ef`, ink `#1b1a1f`; Bricolage Grotesque (headings), Inter (body). Same as the website theme.
- Top: Hamburg aerial (`cards/assets/hh-skyline.jpg`, cropped from `hh_pizza_red.png`; the source has a "Polizei Hamburg" watermark bottom-left, keep it out of any crop). It is darkened only behind the text; the portrait side stays light.
- Bottom-right: the original 2023 artwork (`cards/assets/pizza-base.png`, `cards/assets/basil.svg`), exported from the vector objects inside `speaker_cards/post-1--speaker.psd`. Use only original artwork for toppings; don't draw new ones.
- No URL on the card; the conference name is enough.
