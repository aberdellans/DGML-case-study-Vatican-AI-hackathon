# DGML case study: Vatican AI hackathon

**The letters of the Masters of the Order of Preachers, made answerable by AI. Winner of the hackathon at the Builders AI Forum, Rome, 7 November 2026.**

Can an AI assistant answer from an institution's own documents, quote them exactly, say who is speaking, and show the page? This case study tests that on 98 letters of six Masters of the Order of Preachers, written from 1975 to 2026.

The letters went through [DGML](https://github.com/dgml-io/dgml-spec), the Document Graph Markup Language. DGML turns each document into XML in which every element says what it is and where it sits on the page. A Dominican friar asked for the pilot, and the Order provided the letters. Most of the work was done in one day, at the CDCF + EvLab Hackathon of the Builders AI Forum, held at the Pontifical University of the Holy Cross in Rome on 7 November 2026. The project won the hackathon.

Everything needed to check the claims is in this repository: the output, the code, the tests, and the working log.

## The result in brief

| | |
|---|---|
| **Corpus** | 98 letters, 604 pages, 361,111 words, five languages |
| **Output** | 4,470 citable passages and 7,620 tagged elements, under a closed vocabulary of 36 tags |
| **Speed** | The full run of 93 letters took 4 minutes 55 seconds, in six parallel processes |
| **Model fees** | $20.91 for DGML generation: $0.63 for a five-letter pilot, $13.12 for the full run, $7.17 to regenerate 27 letters |
| **Fidelity** | DGML matched a median of 100 percent of each letter's words to their place on the page. 84 of 98 letters are at 99 percent or more. The lowest is 85.7 |
| **Retrieval** | On "which popes do the Masters quote", Claude with DGML answered in 45 seconds. Claude over the same letters as plain text took 85 |
| **Accuracy** | The plain-text run listed three popes as quoted whom the letters only mention. The DGML run listed none |
| **What the tags missed** | Two quoted popes. A review pass and a second lookup step now find both |

These are demonstration tests on a handful of questions. They are not a formal evaluation. [`docs/evaluation.md`](docs/evaluation.md) gives each test, its numbers, where its records are, and what it does not show.

![Same question, same model, two ways: time, tokens, and errors with the letters as plain text and with DGML](demo/dgml-vs-chat/stills/scene-9.jpg)

## The need

The letters hold fifty years of a religious superior's counsel on preaching, study, community, and mission. To learn what the Masters said on a theme, someone reads 604 pages.

A usual "chat with your documents" tool does not solve this well. It cuts pages into pieces by length and sends the model the few pieces that look closest to the question. It can miss passages, and it can confuse who said what. That matters here. A Master quoting a pope is not the Master speaking. A Master's letter is counsel to his Order, not Church teaching.

The friar's question was plain. Can an assistant answer from these letters accurately, and show where each answer comes from?

## What DGML adds

A PDF holds text in visual order and nothing more. A model given a PDF has to guess what is a heading, what is a quotation, and who is speaking. DGML makes that explicit once, at ingest, so every later model gets it for free.

Each letter becomes one XML tree. Every element says two things:

- **What it is on the page:** a section, heading, paragraph, list item, or footnote.
- **What it means:** a tag from a vocabulary written for these letters, such as `Exhortation`, `Anecdote`, `MagisterialQuotation`, or `ScriptureReference`.

Every element also keeps its page and position. Here is one passage, shortened:

```xml
<docset:Reflection>We are all “good stewards of God’s varied grace”
  (<docset:ScriptureReference>1 Peter 4.10</docset:ScriptureReference>) ...
  <docset:PlaceMentioned>Vietnam, China and Japan</docset:PlaceMentioned> ...
  <docset:MentionedDate>seventeenth century</docset:MentionedDate> ...
  <docset:SaintOrBlessed>St Dominic Uy</docset:SaintOrBlessed> ...
  <docset:PersonReference>Peter Ching</docset:PersonReference> ...
</docset:Reflection>
```

It is passage `8rvh8qewcu0f:0038`: Timothy Radcliffe, *The Mission of the Dominican Family*, 2000, pp. 5-6. An answer can cite it that way, and anyone can open the page and check.

![The 36 tags in five families, with counts, and one tagged passage](demo/schema-motion/stills/scene-7.jpg)

## What was built

```text
98 PDFs  ->  DGML pipeline  ->  98 DGML files  ->  quotation review  ->  index  ->  corpus pack
             transcribe         one tree           who speaks in         one record   a guide, a catalog,
             label              per letter         each quotation        per passage  one file per tag,
             ground                                                                   one file per letter
             link
```

1. **A pilot first.** Five letters, one from each era: 32 pages, $0.63, about 8 minutes. It showed the problems before money was spent on the rest.
2. **A closed vocabulary.** [`src/letters/letters-schema.json`](src/letters/letters-schema.json) holds 36 tags, each with a one-line description. It began with 27. The pilot showed what was missing, and two rounds of review took it to 35 and then 36.
3. **The full run.** The DGML reference pipeline transcribed each page, labeled each block and phrase, matched every word back to its page, and added links. The other 93 letters ran as six docsets at once.
4. **Two checks after DGML.** A second pass gave Claude each quotation with its neighbouring paragraphs and the letter's footnotes, and asked who speaks. Then a sweep looked for quotations the labeler had not tagged.
5. **A corpus pack.** [`build_views.py`](src/letters/build_views.py) writes the DGML out as plain files laid out for lookup: a guide, a catalog, one file per tag that gathers every use with its citation, and one file per letter. Nothing has to be computed when a question comes in.
6. **A skill that holds only the method.** [`dgml-retrieval`](src/dgml-retrieval/SKILL.md) teaches an assistant to find a pack's guide, map the question to tags, open the tag file, read the passage, and cite it. It names no corpus and holds no data.
7. **One folder beside the originals.** Everything DGML added sits in a single `DGML` folder next to the PDFs. The PDFs do not change. [`letters/`](letters/) mirrors that layout.

The technical account, with every command, is in [`src/letters/README.md`](src/letters/README.md).

## What it showed

### The text is faithful to the page

DGML checks each word of its transcription against the page. Across the 98 letters the median match is 100 percent and the mean is 99.2. Seventy-one letters match completely, and 84 are at 99 percent or more. Four fall below 95 percent. The lowest, at 85.7, is a letter of 2019, and one of the four is a Christmas card that exists only as an image. Per-letter figures are in [`evaluation/pipeline/grounding.csv`](evaluation/pipeline/grounding.csv).

A second check ran the other way and counted page words missing from the DGML. After the fix described below, 215 words were missing across the corpus. They were page furniture and one printed music score.

### It is fast and cheap to make

| Run | Letters | Model fees |
|---|---|---|
| Pilot | 5 | $0.63 |
| Full run, with a relabel of the pilot | 93 | $13.12 |
| Regeneration in text mode | 27 | $7.17 |
| **Total** | **98** | **$20.91** |

The full run took 4 minutes 55 seconds. Transcription is most of the cost, since the model reads page images. The breakdown by step is in [`evaluation/pipeline/usage-by-run.csv`](evaluation/pipeline/usage-by-run.csv). The two quotation checks ran outside this log. The larger one read 991,000 tokens and wrote 47,000. Its dollar cost was not recorded.

### A question becomes a lookup

"Which popes do the Masters quote?" maps to two tags. The lookup returns 81 passages in 37 letters, from 11 popes, each with its speaker and page. You can run it on a fresh clone, with no key:

```bash
python3 src/letters/query.py find MagisterialQuotation,OtherAuthorQuotation --value Pope --limit 1000
```

That output is about 10,000 tokens. All 98 letters come to about 470,000. Both figures are estimates from character and word counts.

The same question was put to Claude twice: once with the DGML index and skill, and once with the same letters as plain text files.

| | Letters as plain text | With DGML |
|---|---|---|
| Time to answer, run 1 | 84.5 s | 45.1 s |
| Tokens used, run 1 | 136,470 | 102,250 |
| Popes listed as quoted who are only mentioned, run 2 | 3 | 0 |
| Quoted popes missed, run 2 | 1 | 2 |

The last row is the honest one. The tags missed Gregory the Great and John XXIII, and the plain-text run found them. Because tags can be seen, they can be fixed:

- A sweep found 724 stretches of quoted words with no quotation tag. The review judged 649 to be quotations, and 641 are now tagged. Gregory the Great is among them. `MagisterialQuotation` went from 64 uses to 133.
- John XXIII is quoted in five words, "I am Joseph, your brother", too short for the sweep. So the method gained a step: for "every" or "which" questions, make a second pass through the person tags.

After both fixes, the answer listed 12 popes quoted, each checked word for word, and 8 popes correctly listed as only mentioned. That fuller answer cost more: 177,000 tokens and 4.5 minutes, because the assistant read 17 whole letters to check its quotations. The method now tells it to read only the passage.

### Answers say whose words they are

The labeler sees one block at a time, so it often cannot tell who is speaking. The quotation review rechecked 277 tagged quotations and moved 60 to another category. Of the 277 speakers, 268 are named in the letter's text or a footnote. Two rest only on the model recognizing the words, and they are marked so.

Two test questions show the effect:

- **"Find every quotation of Simone Weil."** Both were found, on pp. 2 and 3 of Radcliffe's *The Wellspring of Hope*, 1995, with their footnotes.
- **"What has a Master written about artificial intelligence?"** One passage, on p. 10 of Timoner's letter of 2 August 2025. The answer gave the words to the theological commission's report that the Master sent with the letter, not to the Master. It did not stretch further.

### The assistant can reason across the corpus, and the data must let it

Block tags are grouped by author and date, so questions about style and change over time become possible. Radcliffe tells 102 of the 178 tagged stories, about 11 for every 10,000 words. No other Master reaches 5. Byrne exhorts most, about 16 times for every 10,000 words.

A test of this kind of question, on 9 November, exposed a gap in the data, not in the model. Some letters are not all their Master's own words: a message from four Masters, parts written by other brothers, a commission's report, the same text in several languages. Counts by author were misleading until [`letter-notes.json`](src/letters/letter-notes.json) recorded those letters, with evidence, and the skill gained one step: check who wrote what before crediting words or counts to an author.

### It works where the files already are

The archive sat in Google Drive. One `DGML` folder went in beside it. Through the Drive connector alone, Claude found the guide by search, read a 306 KB tag file whole, and gave the same three answers. The demonstration is in [`docs/demo-drive.md`](docs/demo-drive.md).

The same pack also comes in a flat layout for a Claude Project and in eight files for any assistant that takes uploads. The method comes as a skill and as plain instructions. Only Claude was tested.

## What went wrong, and what fixed it

Most of what this pilot taught came from its failures. The times are from [`docs/working-log.md`](docs/working-log.md).

| What went wrong | Why | The fix |
|---|---|---|
| The pilot labeler coined vague tags, such as `ReflectivePassage` and `Thematic` | The seed vocabulary had no tags for the shape of an argument | A closed vocabulary with structural tags |
| Kafka, Chenu, and Augustine were tagged as magisterial. Every place mentioned was tagged as the place of writing | With no proper tag, the model picks the nearest one | New tags, `OtherAuthorQuotation`, `PlaceMentioned`, and `MentionedDate`, and each boundary stated in the description |
| A quotation from the Archbishop of Canterbury was tagged as magisterial | The description was too loose | It now says "of the Catholic Church" and excludes leaders of other Churches |
| The first full run failed on every file | DGML sends one thinking setting to both models, and the two models accepted different settings | One model, Claude Sonnet 5.5, for both passes |
| Two Masters each wrote `The Rosary.pdf` | DGML refuses two files of one name in a docset | Same-named files go to different docsets |
| The faster `lines` transcription dropped whole passages in 27 of 93 letters, about 2,300 words | Text copied from the PDF layer lost them | Those 27 were regenerated in `text` mode. Missing words fell from 2,336 to 215 |
| Aquinas was tagged as an outside author | The attribution sat in another sentence or a footnote | The quotation review, which reads the neighbours and the footnotes |
| The reviewer called the Acts of a General Chapter a text of a bishops' conference | A wrong answer had been copied into the prompt as an example | The example was removed and the reviewer was taught how Chapter Acts are cited |
| 538 passages held a quotation with no tag | The labeler tags less than it should | The untagged sweep |
| 50 tag values were spelled two or three ways | Model output varies | The index merges values that differ only in case, punctuation, or a title |
| Every data fix meant uploading the skill again | The data lived inside the skill | The method went into the skill and every fact into the pack |

## Limits

- **The tests are small.** A handful of questions, run once or twice. There is no gold set, so precision and recall of the tags were not measured. Before the review, a spot check of 25 `MagisterialQuotation` tags found one clear error.
- **No chat tool was measured.** The baseline is Claude reading the letters as plain text files. That is a stronger baseline than a typical chunk-and-embed tool, but it is not one.
- **Not every run was saved.** Run 1 of the comparison is in [`evaluation/skill-vs-plain-text/`](evaluation/skill-vs-plain-text/). Run 2 and the later tests survive only as log lines. The log does not record which Claude model answered.
- **Token figures for the corpus and the lookup are estimates.**
- **One model family.** The pipeline ran on Claude, and only Claude was tested as the answering assistant.
- **Tags are a model's judgment.** They are precise but not complete. Words reported without quotation marks carry no quotation tag. Two letters print no date.
- **Proof of origin was only tried.** A Merkle proof for one element of one letter was computed with the DGML reference library. It failed, as it should, when one word was changed. Nothing was anchored on a chain.

## Care

The pilot went through a design review for AI builders. Three items stay open for anyone who repeats it.

1. **A person stays accountable.** A model assigned the tags. Every answer cites the page and the original PDF, so a person checks before relying on it.
2. **Authority.** The letters are a religious superior's counsel, not magisterial teaching. The pack's guide tells the assistant so, and that a quoted pope's words carry the pope's authority. Whether assistants keep to that was tested on a few questions only.
3. **Data to the provider.** Any assistant sends what it reads to its provider. The Order provided these letters for the pilot. Another archive must decide first what may go to a model, and keep out anything touching confession, minors, or pastoral care.

## Try it

**Query the index.** Python 3.10 or later, standard library only, no key.

```bash
python3 src/letters/query.py letters
python3 src/letters/query.py concept --list
python3 src/letters/query.py search "study and preaching" --master Radcliffe
python3 src/letters/query.py find MagisterialQuotation --value "Paul VI"
```

**Ask an assistant.** Upload the eight files in [`try-it/For upload/`](try-it/For%20upload/) to a Claude Project, a custom GPT, or a similar tool. In Claude, also upload [`try-it/dgml-retrieval.zip`](try-it/dgml-retrieval.zip) under Settings, Capabilities, Skills. Elsewhere, paste [`try-it/Instructions for any AI assistant.txt`](try-it/Instructions%20for%20any%20AI%20assistant.txt) into the tool's instructions. Then ask:

1. Which popes do the Masters of the Order quote, and which do they only mention?
2. Find every quotation of Simone Weil in the letters.
3. What has a Master of the Order written about artificial intelligence?
4. Compare how the six Masters write. Who tells stories, and who exhorts the brothers and sisters most? Allow for how much each one wrote.

[`try-it/Start here.pdf`](try-it/Start%20here.pdf) says what a good answer to each contains. It was written for the friar who holds the PDFs, so it speaks of "your archive".

**Watch the films.** Two short motion graphics, built from the real counts: [`demo/schema-motion/`](demo/schema-motion/) (90 seconds, how the vocabulary grew) and [`demo/dgml-vs-chat/`](demo/dgml-vs-chat/) (165 seconds, how DGML differs from chat with your documents). Open `index.html` in a browser, or play the `.mp4`.

## Run the pipeline

You need the letters' PDFs, the DGML reference implementation, and an Anthropic API key.

```bash
git clone https://github.com/dgml-io/dgml ../dgml      # this pilot ran commit 4a8d725
cp .env.example .env                                    # then run src/letters/set_key.sh
src/letters/ingest.sh "path/to/letters.zip"             # unzip, render pages, local OCR. No API calls.
python3 -I src/letters/add_to_docset.py --shards 6      # split the files into 6 docsets
src/letters/run_all.sh                                  # generate, review quotations, index, build the pack
```

The scripts suit any folder of PDFs. For another corpus, write a vocabulary in the shape of `letters-schema.json` and the corpus wording in `corpus.json`.

## What is in this repository

| Path | Contents |
|---|---|
| [`letters/DGML/`](letters/DGML/) | Everything DGML added to the archive, as built on 9 November 2026: the corpus pack, each letter in DGML, the vocabulary, the grammar, and the quotation review |
| [`data/index/`](data/index/) | The index `query.py` reads: one record per letter, per passage, and per tag |
| [`try-it/`](try-it/) | The skill, plain instructions, the pack in eight files for upload, and the guide with demonstration questions |
| [`src/letters/`](src/letters/) | The pipeline: ingest, generate, review, index, build the pack and the package, and mask email addresses before publishing |
| [`src/dgml-retrieval/`](src/dgml-retrieval/SKILL.md) | The retrieval skill. It works for any corpus prepared this way |
| [`evaluation/`](evaluation/) | The pilot's output and first vocabulary, the saved comparison runs with their grading, and the grounding and cost figures |
| [`demo/`](demo/) | The two films, their stills, and the script that exports them to video |
| [`docs/evaluation.md`](docs/evaluation.md) | Every test, with numbers, records, and caveats |
| [`docs/working-log.md`](docs/working-log.md) | The log kept during the work, one line per decision or lesson |
| [`docs/demo-drive.md`](docs/demo-drive.md) | The demonstration in Google Drive |
| [`docs/briefing.pdf`](docs/briefing.pdf) | A two-page briefing for peers |

The letters' PDFs are not in this repository. The Order holds them.

## Lessons for the next archive

- **Run a pilot on five documents.** It cost 63 cents and found the vocabulary's gaps.
- **Write the descriptions with care.** The model matches text against them. Say what a tag excludes.
- **Close the vocabulary.** A model with no proper tag uses the nearest one.
- **Split the corpus to go fast.** DGML labels one document at a time within a run, so parallel docsets are the speedup.
- **Review the quotations.** Who speaks is the fact a labeler most often gets wrong, and the one a reader most needs.
- **Put the method in the skill and every fact in the data.** New documents then change one folder and nothing else.
- **Tags make lookups fast, but they are not a complete list.** Build the second pass into the method.
- **Test inference, not only lookup.** An inference test finds what a lookup test never will.
- **Check a model's attribution before you turn it into an example.**

## License and rights

The code, the retrieval skill, and the documentation are under the [Apache License 2.0](LICENSE), the license the DGML project names for its own code.

The letters are the work of the Masters of the Order of Preachers. The Order provided them for this pilot, and their text appears here, in DGML and in the files built from it, on that basis. The license does not cover that text, and nothing in this repository grants rights in it. Ask the Order before reusing it. See [`NOTICE`](NOTICE).

The letters print contact email addresses in their letterheads and in a few lists. In this repository each one is replaced with `[email removed]`. Everything else is as the pipeline wrote it.

## Thanks

To the Dominican friar who asked for the pilot, and to the Order of Preachers for the letters. To the Catholic Digital Commons Foundation, Evangelization Lab, and the Leonum Institute, who convened the hackathon at the Builders AI Forum in Rome. To the authors of [DGML](https://github.com/dgml-io/dgml).
