# Beyond chat with your documents: motion graphic

A 165-second animation in 13 scenes for the showcase. It shows how DGML differs from the usual "chat with your documents" tool, using the 98 letters of the Masters of the Order. It covers retrieval by meaning, token use, data control, proof of origin, and what this means for Church institutions.

## Present it

1. Open `index.html` in Chrome. It needs no internet, server, or install.
2. Press **F** for full screen. The stage is 16:9 and letterboxes on other screens.
3. Let it run, or step through it by hand.

| Key | Action |
|---|---|
| Space, →, ↓, Page Down, Enter, click | Next scene |
| ←, ↑, Page Up, Backspace | Previous scene |
| R or Home | Restart from the title |
| End | Jump to the last scene |
| P or K | Pause and resume |
| 1 to 9 | Jump to scenes 1 to 9 |
| 0 | Jump to scene 10 |
| F | Full screen on or off |
| H | Show or hide the key hint |

A clicker that sends Page Up and Page Down works. The last scene holds until you press a key. The number keys match the Roman numerals on screen: key 9 shows "IX · Measured".

## Scenes

| # | Scene | Seconds | What it shows |
|---|---|---|---|
| 1 | Title | 6 | Beyond chat with your documents |
| 2 | The usual way | 13 | A page cut by length, so Paul VI lands in one piece and his words in the next. Pieces become points, and the five nearest go to the model. |
| 3 | Resemblance | 15 | All 4,470 passages. 207 name a pope, 41 of those quote one, and 40 more quote a pope without naming him. |
| 4 | The closest few | 9.5 | 81 passages quote a pope. A chat tool sends the closest 8. |
| 5 | DGML reads first | 12.5 | Any file goes in, four stages run, and four layers come out: meaning, position, proof, and readable XML. |
| 6 | One letter as a tree | 16 | The DGML tree of Byrne's *The Ministry of Preaching* (1989), and the schema entry for MagisterialQuotation |
| 7 | The schema grows | 12.5 | 27 to 35 to 36 tags, with people in the loop. The same protocol works on other collections. |
| 8 | Ask by meaning | 14 | "Which popes do the Masters quote?" becomes a tag lookup: 81 passages, 37 letters, 11 popes, about 10,000 tokens |
| 9 | Measured | 13 | The skill against plain text on the same question, and what the tags missed |
| 10 | Control | 13.5 | Send the paragraph, not the archive. Any model, including a local one. |
| 11 | Trust | 14.5 | An answer, its page, its box on the page, and a hash proof that fails when one word changes |
| 12 | For the Church | 14 | Five kinds of institutions, a namespace for each, and a citation checker that rejects an invented paragraph |
| 13 | In short | 11 | Six contrasts and the closing line |

## URL options

- `index.html#6` starts at scene 6.
- `index.html?hold` stops auto-advance. Use the keys to move.
- `index.html?t=8000#6` freezes scene 6 at 8 seconds. This is how the stills were made.

`stills/` holds one JPEG per scene at 1920x1080, as a fallback if the browser fails.

## Where the numbers come from

Every number comes from this repo's data as of 14:09 on 7 November 2026, from `docs/working-log.md`, or from the DGML documentation. The data sits in the script. Update it there if the index is rebuilt.

- **98 letters, 604 pages, 5 languages, 4,470 passages:** `data/index/letters.json` and `passages.jsonl`. The languages are English, Spanish, French, Latin, and Italian.
- **207, 41, and 40 (scene 3):** counted from `passages.jsonl`. "Names a pope" means the passage text matches a list of papal names and titles. "Quotes a pope" means a MagisterialQuotation or OtherAuthorQuotation tag whose speaker starts with "Pope". The 40 are passages that quote a pope while the name sits in a footnote or the paragraph before.
- **81 passages, 37 letters, 11 popes (scenes 4 and 8):** `query.py find MagisterialQuotation,OtherAuthorQuotation --value Pope --limit 1000`. Nine popes are tagged as Magisterium. Gregory the Great and Leo the Great are tagged as Church Fathers.
- **The 7 lookup rows (scene 8):** real rows from that lookup. Titles are shortened.
- **About 470,000 tokens:** an estimate for 361,111 words at about 1.3 tokens a word.
- **About 10,000 tokens:** the pope lookup prints 40,258 characters, at about four characters a token. 470,000 divided by 10,000 gives "about 47 times less".
- **28 percent fewer characters:** stripping layout attributes from the 98 DGML files, as `dgml4models` does before sending DGML to a model. The DGML docs claim 20 to 40 percent.
- **The tree (scene 6):** real rows from the Byrne letter's DGML file, shortened. The schema panel quotes `full-schema.rnc`, which DGML writes at the end of a run. "124 elements" and "20 of 36 tags" are counted from that file.
- **27, 35, 36 tags (scene 7):** log, 11:21, and `src/letters/letters-schema.json`.
- **119 teachings, 23 sources:** the citation index of a separate, private project, a Catholic Faith and Morals skill, counted by its citation checker.
- **67 files, 8 document types:** the finance samples in the DGML spec repo.
- **85 s against 45 s, 136,000 against 102,000 tokens, and the pope errors (scene 9):** log, 12:32 and 12:36. Rows 1 and 2 come from the first run, rows 3 and 4 from the second.
- **724 found, 641 tagged:** log, 13:46.
- **The proof (scene 11):** computed today with `dgml_core.merkle` from the DGML reference implementation, over the 1976 letter's DGML file. The leaf is element 25 of 115, and the proof path has 7 steps. Changing "perfectly" to "faithfully" makes the proof fail.
- **CCC 3001:** the Catechism has 2,865 paragraphs. That project's citation checker rejects 3001.

## Honest limits

- **No chat tool was measured.** Scenes 2 to 4 show how a typical chat-with-documents tool works. The "8 pieces" setting is typical, not measured. Scene 9 compares Claude with the DGML skill against Claude reading the letters as plain text files, which is a stronger baseline than a chat tool.
- **Token figures are estimates.** The corpus figure comes from a word count, the lookup figure from a character count.
- **The pilot used Claude through the API.** The scene on model choice says what DGML allows, not what we ran.
- **Nothing was anchored on a chain.** The proof was computed today. Only hashes would go on a chain.
- **The proof covers the file as DGML wrote it.** In that file the Pius XI quotation carries the tag OtherAuthorQuotation. The quotation review moved it to MagisterialQuotation in the index, not in the hashed file.
- **Pope counts.** The 13:46 log line says ten popes are tagged. The index lists 11 papal speakers: nine under MagisterialQuotation and two Church Fathers under OtherAuthorQuotation. John XXIII is quoted too, in words too short for the sweep, so a full answer also needs the PersonReference search (log, 14:05).
- **Names and descriptions of tags were written by people.** Parents, examples, and counts in the schema were observed by DGML in the letters.
- **The `cdcf:` link is the next step.** It is not built.
- **Church documents are paraphrased.** *Magnifica Humanitas* ¶67, ¶101, ¶105, ¶108, and ¶178 were checked with that project's citation checker. The letters are quoted only in short phrases.

## The look

Black and white, as in the Dominican habit and cappa, with one vermilion red, the red of the rubrics in a missal. Kickers, DGML tag names, and the progress line are in that red. Scenes about the usual chat tool carry a grey kicker, and what DGML finds is shown in white. Scene numbers are Roman numerals, and the corner mark is the Dominican cross: a cross fleury, gyronny of eight, black and white. The tag families take liturgical colours: blue for the letter frame, green for the argument, red for sources and quotations, gold for people, places, and dates, and violet for notes.

Headings use Hoefler Text and the rest Avenir Next. Both come with macOS. On another computer the page falls back to Baskerville or Georgia and Arial, and lines may wrap a little differently, so present from a Mac if you can.

## The video

`dgml-vs-chat.mp4` is the film as a video: 1920x1080, 30 frames a second, H.264, no sound, 2 minutes 44.5 seconds. It plays the 13 scenes back to back with the page's timing and shows no key hint. Use it to share the film, or where a browser cannot run the page.

The video is rendered frame by frame in headless Chrome, so no frame is dropped. If the page changes, make it again from the repo root:

```bash
demo/video/export.sh dgml-vs-chat
```
