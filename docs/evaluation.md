# Evaluation

This page lists every test behind the case study: what was run, what came back, where the record is, and what the test does not show. Times are Rome time. The source for anything marked "log" is [`working-log.md`](working-log.md).

These are demonstration tests. They were run during a one-day build and its follow-up, on a handful of questions. They are not a formal evaluation.

## 1. The corpus

| | |
|---|---|
| Letters | 98 |
| Masters | 6: Couesnongle (9 letters), Byrne (13), Radcliffe (13), Azpiroz Costa (14), Cadoré (21), Timoner (28) |
| Years | 1975 to 2026. Two letters print no date |
| Pages | 604 |
| Words | 361,111 |
| Languages | English in 95 letters, Spanish in 7, French in 6, Latin in 3, Italian in 2 |
| Passages | 4,470 |
| Tagged elements | 7,620, under 36 tags |

Source: [`data/index/letters.json`](../data/index/letters.json), `passages.jsonl`, and `concepts.json`. To recount:

```bash
python3 src/letters/query.py letters
python3 src/letters/query.py concept --list
```

## 2. Fidelity to the page

**What was measured.** DGML's grounding step matches every word of its transcription to a position on the page. The figure per letter is the share of words it matched.

**Result.** Median 100 percent, mean 99.24, lowest 85.7. Seventy-one of 98 letters match completely. Eighty-four are at 99 percent or more.

| Below 95 percent | Match |
|---|---|
| Cadoré, Letter to the Dominican Family, 26 March 2019 | 85.7 |
| Azpiroz Costa, Evangelization of those close to us, a Grace: Rosary Teams | 86.5 |
| Timoner, Christmas card 2024, an image | 90.0 |
| Cadoré, On the Opening of the Jubilee, 21 September 2015 | 94.7 |

**Record.** [`evaluation/pipeline/grounding.csv`](../evaluation/pipeline/grounding.csv), one row per letter, taken from the DGML run reports.

**A second check.** A count of page words missing from the DGML found 2,336 after the first full run. The faster `lines` transcription had dropped whole passages in 27 of 93 letters. After those 27 were regenerated in `text` mode, 215 words were missing, all page furniture or one printed music score (log, 12:12 and 12:22).

**What it does not show.** Grounding checks that the words are on the page. It does not check that a tag is right.

## 3. Cost and speed of generation

| Run | Letters | Transcribe | Label | Links | Total |
|---|---|---|---|---|---|
| Pilot, done at 10:57 | 5 | $0.41 | $0.14 | $0.08 | $0.63 |
| Full run, with a relabel of the pilot, 11:21 to 11:34 | 93 | $7.06 | $3.61 | $2.46 | $13.12 |
| Regeneration in text mode, about 12:12 | 27 | $4.95 | $1.32 | $0.89 | $7.17 |
| **Total** | | | | | **$20.91** |

- The pilot took about 8 minutes. The full run of 93 letters took 4 minutes 55 seconds, as six docsets in parallel (log, 11:34).
- The pilot ran on Claude Haiku 4.5. From the relabel on, labeling used Claude Sonnet 5.5, and the full run used it for both passes.
- A first attempt at the full run failed at once on all 91 transcription calls, at no cost. The cause is in the log at 11:25.

**Record.** [`evaluation/pipeline/usage-by-run.csv`](../evaluation/pipeline/usage-by-run.csv), summed from the DGML workspace's usage log.

**Not in this total.** The two quotation checks called the API directly, outside that log. The untagged sweep read 991,000 tokens and wrote 47,000 (log, 13:46). Their dollar cost was not recorded.

## 4. The vocabulary

| Version | Tags | What changed |
|---|---|---|
| 1, the seed | 27 | Written before any letter was labeled |
| 2 | 35 | Added `PlaceMentioned`, `MentionedDate`, `OtherAuthorQuotation`, `ThematicSection`, `Reflection`, `ReflectionQuestion`, `Anecdote`, `HistoricalNarrative`. Closed the vocabulary |
| 3 | 36 | Added `UnattributedQuotation`, with the quotation review |

**What the pilot found** (log, 10:57 and 11:15). With the seed vocabulary, DGML coined vague tags of its own. The labeler tagged Kafka, Chenu, and Augustine as `MagisterialQuotation`, and every place a letter mentioned as `PlaceOfWriting`. The cause was missing tags.

**After version 2** (log, 11:28 and 11:31). `PlaceOfWriting` held only "Santa Sabina, Rome". One quotation from the Archbishop of Canterbury was still tagged as magisterial, so the description was tightened. Two Aquinas quotations landed under `OtherAuthorQuotation`, which led to the quotation review.

**Record.** The pilot's five DGML files and the grammar DGML wrote for them are in [`evaluation/pilot/pilot-v1/`](../evaluation/pilot/pilot-v1/). The current vocabulary is [`src/letters/letters-schema.json`](../src/letters/letters-schema.json). The current grammar is in [`letters/DGML/Schema and review/`](../letters/DGML/Schema%20and%20review/).

## 5. The quotation review

**Tagged quotations** (log, 12:15 and 12:22). Claude Sonnet 5.5 rechecked each tagged quotation with its neighbouring paragraphs and the letter's footnotes.

| | |
|---|---|
| Quotations checked | 277 |
| Moved to another category | 60 |
| Speaker named in the letter's text | 240 |
| Speaker named in a footnote | 28 |
| Speaker only recognized by the model | 2 |
| No speaker named | 7 |

**Untagged quotations** (log, 13:46). A sweep took every stretch of 8 or more words in quotation marks that carried no quotation tag.

| | |
|---|---|
| Stretches found | 724 |
| Judged to be quotations | 649 |
| Judged to be titles or the author's own words | 75 |
| Tagged in the index | 641 |
| `MagisterialQuotation` uses, before and after | 64, then 133 |

**Record.** [`letters/DGML/Schema and review/quote-review.json`](../letters/DGML/Schema%20and%20review/quote-review.json) holds every decision with its evidence.

**What it does not show.** The review is a model checking a model. A spot check of 25 `MagisterialQuotation` tags before the review found one clear error (log, 11:40). No sample was checked by hand after it. Treat a speaker whose basis is "recognized" as a lead to verify.

## 6. Retrieval: the same question two ways

**Setup** (log, 12:32 and 12:36). Two questions were put to Claude twice. One arm had the first version of the skill, which held the index, each letter's DGML, and a query script. The other arm had the same letters as plain text files with page markers, in [`evaluation/skill-vs-plain-text/baseline-letters/`](../evaluation/skill-vs-plain-text/baseline-letters/). The log does not record which Claude model answered. Both arms used the same one.

**Run 1.** The prompts, answers, timings, and grading are saved in [`evaluation/skill-vs-plain-text/`](../evaluation/skill-vs-plain-text/).

| Question | Arm | Time | Tokens | Graded checks passed |
|---|---|---|---|---|
| Which popes do the Masters quote, and on what subjects? | With DGML | 45.1 s | 102,250 | 3 of 3 |
| | Plain text | 84.5 s | 136,470 | 3 of 3 |
| Three quotations on study, for a talk to novices | With DGML | 17.4 s | 88,353 | 4 of 4 |
| | Plain text | 19.2 s | 84,676 | 3 of 4 |

- Every quotation in all four answers was word for word in the letters.
- On the pope question, both arms named all nine popes then tagged. The plain-text arm also found two John XXIII quotations the tags had missed.
- On the study question, the plain-text arm took all three quotations from one letter, so it failed the check for two different Masters. The DGML arm drew on Byrne and Radcliffe and gave passage ids.

**Run 2**, the pope question again. Only the log line survives.

| | With DGML | Plain text |
|---|---|---|
| Time | 44 s | not recorded |
| Tagged popes named | 9 of 9 | 8 of 9. Missed Pius XII |
| Quoted popes found beyond the tags | none | Gregory the Great, John XXIII |
| Popes listed as quoted who are only mentioned | none | Innocent III, Leo XIII, Pius V |

**What the two runs show together.** The DGML arm was faster on the lookup question and made no false attributions. It was also bounded by its tags: it missed two popes the tags did not carry. That finding led to the untagged sweep and to the second pass in the method.

**What they do not show.** Two questions and two runs are too few to measure anything. Grading was by script and checks only what a script can: names, exact words, page citations. No chat-with-documents product was tested.

## 7. Tests after the fixes

None of these saved a transcript. Each is a log line.

| When | Setup | Questions | Result | Cost |
|---|---|---|---|---|
| 7 Nov, 14:05 | The pack as plain files, read with file tools only. No script | Which popes are quoted, which only mentioned | 12 quoted, all checked word for word, John XXIII among them through `PersonReference`. 8 correctly listed as only mentioned | 177,000 tokens, 4.5 minutes |
| 7 Nov, 14:17 | The generic skill and the pack, nothing else | Simone Weil; artificial intelligence | Both Weil quotations with footnotes. The one AI passage, given to the commission's report and not to the Master | 125,000 tokens, 4 minutes for both |
| 7 Nov, 14:30 | The Google Drive connector alone | Popes; Simone Weil; artificial intelligence | All three matched the answers above. A 306 KB tag file arrived whole | not recorded |
| 9 Nov, 13:56 | The generic skill on the eight upload files | Simone Weil; study over fifty years; how the Masters' styles differ | Weil and study were right. Four quotations checked from the study answer were word for word on the cited pages. The style question exposed the data gap described below | 298,000 tokens, 15 minutes |

**The 14:05 answer cost more than the plain-text run.** The assistant read 17 whole letter files to check its quotations. The skill now says to read only the passage. No rerun measured the effect.

**The data gap of 9 November.** Some letters are not all their Master's own words. Timoner's Easter 2020 message and his 2021 centenary letter hold sections by former Masters. Four brothers wrote Parts I to IV of Azpiroz Costa's Letter on Itinerancy. Most of Timoner's letter of 2 August 2025 is a commission's report. Several letters print the same text in more than one language. Counted plainly, Timoner has 27 tagged stories. Without those letters he has 4. The fix was in the data: [`letter-notes.json`](../src/letters/letter-notes.json), catalog notes, word and language columns, and one step in the skill. A second test of the inference question was stopped before it finished, so the fix is not confirmed by a rerun.

## 8. How much the model reads

| | Size | How it was counted |
|---|---|---|
| All 98 letters | about 470,000 tokens | 361,111 words at about 1.3 tokens a word |
| The pope lookup, all 81 passages | about 10,000 tokens | 40,258 characters at about 4 characters a token |
| DGML with layout attributes stripped | 28 percent fewer characters | Measured over the 98 DGML files |

The first two are estimates, not tokenizer counts. The ratio, about 47 to 1, compares one lookup's output with the whole corpus. A full answering session uses far more than the lookup, as the tables above show.

## 9. Proof of origin

DGML can hash any element of a document's tree, so one data point can be proved without the whole file. On 7 November a Merkle proof was computed with the reference library over the 1976 letter's DGML file. The leaf was element 25 of 115 and the proof path had 7 steps. Changing one word made the proof fail.

Nothing was anchored on a chain. The proof covers the file as DGML wrote it, before the quotation review changed one tag in the index. This was a trial of the mechanism, not a test of it.

## What would make this a real evaluation

- A gold set: a sample of passages tagged by hand, to measure the tags' precision and recall.
- A fixed question set, with answers agreed in advance, run several times in each arm.
- A real chunk-and-embed baseline, and at least one assistant that is not Claude.
- Saved transcripts and the model's name for every run.
- A reader from the Order judging whether the answers are useful, not only whether they are exact.
