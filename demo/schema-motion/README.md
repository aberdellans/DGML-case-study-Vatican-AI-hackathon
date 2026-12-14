# From letters to a schema: motion graphic

A 90-second animation for the showcase. It shows how the letters of the Masters of the Order became DGML and how the schema grew from what the letters contain. It ends with a question answered with a citation.

## Present it

1. Open `index.html` in Chrome. It needs no internet, server, or install.
2. Press **F** for full screen. The stage is 16:9 and letterboxes on other screens.
3. Let it run, or step through it by hand.

| Key | Action |
|---|---|
| Space, →, ↓, Page Down, Enter, click | Next scene |
| ←, ↑, Page Up, Backspace | Previous scene |
| R or Home | Restart from the title |
| P or K | Pause and resume |
| 1 to 8 | Jump to a scene |
| F | Full screen on or off |
| H | Show or hide the key hint |

A clicker that sends Page Up and Page Down works. The last scene holds until you press a key. The number keys match the Roman numerals on screen: key 2 shows "II · The letters".

## Scenes

| # | Scene | Seconds | What it shows |
|---|---|---|---|
| 1 | Title | 5 | From letters to a schema |
| 2 | The letters | 11 | 98 letters, 604 pages, 361,111 words on a timeline by Master |
| 3 | Reading | 11 | DGML finds structure and page positions: 4,470 passages |
| 4 | Labeling | 10 | The 27-tag seed vocabulary, and the 3 tags DGML coined in the pilot |
| 5 | What the pilot showed | 12 | The nearest-tag problem: three wrong tags and the three new tags that fixed them |
| 6 | Growing the schema | 13 | 27 to 35 to 36 tags, the two quotation reviews, and the model-and-people loop |
| 7 | The schema | 13 | 36 tags in five families with real counts, and one passage lit up |
| 8 | Asking | 15 | "What popes do the Masters quote?" as one tag lookup, with a cited answer |

## URL options

- `index.html#5` starts at scene 5.
- `index.html?hold` stops auto-advance. Use the keys to move.
- `index.html?t=8000#4` freezes scene 4 at 8 seconds. This is how the stills were made.

`stills/` holds one JPEG per scene at 1920x1080, as a fallback if the browser fails.

## Where the numbers come from

Every number comes from the pipeline output of 7 November 2026: `data/index/letters.json`, `passages.jsonl`, `concepts.json`, the quotation review (`letters/DGML/Schema and review/quote-review.json`), `src/letters/letters-schema.json`, the pilot output (`evaluation/pilot/pilot-v1/`), and `docs/working-log.md`. The data sits at the top of the script. Update it there if the index is rebuilt.

The counts were refreshed from the index built at 14:09, after the untagged-quotation sweep (log, 13:46). That sweep moved MagisterialQuotation from 64 to 133 uses, so scenes 7 and 8 changed. The pope counts in scene 8 are quotation elements, so a passage that quotes Paul VI twice counts twice.

- The 470,000 tokens are an estimate for 361,111 words. The 16,000 tokens are the size of `query.py find MagisterialQuotation --limit 1000`: 133 quotations in 126 passages, 63,521 characters, at about four characters a token.
- The answer card in scene 8 is written from the real lookup results and one checked citation (Byrne, *The Role of Study in the Order*, p. 4). It is not a recorded transcript. It names the nine popes under MagisterialQuotation and the two quoted as Church Fathers under OtherAuthorQuotation. It does not claim a full list: John XXIII is quoted in words too short for the sweep, and a search through PersonReference finds him (log, 14:05).
- "Bottom up" means the schema grew from what the labeler found in the letters, through a loop of model labeling and human review. Scene 6 shows that loop. It was not autonomous.
- The letters are quoted only in one short phrase (scene 7) and in names, places, and references.

## The look

Black and white, as in the Dominican habit and cappa, with one vermilion red, the red of the rubrics in a missal. Kickers, DGML tag names, and the progress line are in that red. Scene numbers are Roman numerals, and the corner mark is the Dominican cross: a cross fleury, gyronny of eight, black and white. The tag families take liturgical colours: blue for the letter frame, green for the argument, red for sources and quotations, gold for people, places, and dates, and violet for notes.

Headings use Hoefler Text and the rest Avenir Next. Both come with macOS. On another computer the page falls back to Baskerville or Georgia and Arial, and lines may wrap a little differently, so present from a Mac if you can.

## The video

`schema-motion.mp4` is the film as a video: 1920x1080, 30 frames a second, H.264, no sound, 90 seconds. It plays the 8 scenes back to back with the page's timing and shows no key hint. Use it to share the film, or where a browser cannot run the page.

The video is rendered frame by frame in headless Chrome, so no frame is dropped. If the page changes, make it again from the repo root:

```bash
demo/video/export.sh schema-motion
```
