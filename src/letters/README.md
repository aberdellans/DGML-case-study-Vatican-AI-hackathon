# Letters of the Masters of the Order, as DGML

This folder turns a folder of PDFs into documents any language model can find, read, and cite. The corpus is 98 letters of six Masters of the Order of Preachers, from 1975 to 2026: 604 pages, mostly in English, some in Spanish, French, Italian, and Latin. The Order provided them for this pilot, at the request of a Dominican friar.

The tool is [DGML](https://github.com/dgml-io/dgml-spec), an open XML format for documents. Each letter becomes one XML tree. Every element says two things:

- **What it is on the page:** a section, heading, paragraph, list item, or footnote.
- **What it means:** a tag from our vocabulary, such as `ScriptureReference`, `SaintOrBlessed`, or `MagisterialQuotation`.

Every element also points back to its page and position. So an answer can say "Radcliffe, *The Wellspring of Hope*, 1995, p. 4", and anyone can check it.

## Why this matters

A PDF holds text in visual order and nothing more. A model given a PDF has to guess what is a heading, what is a quotation, and who is speaking. DGML makes that explicit once, at ingest, so every later model gets it for free.

The vocabulary also carries the distinctions a Catholic reader needs. The labeler must decide whether a quotation is Scripture, the Magisterium, a Dominican source, or another author. A model answering from these letters can then say whose words it is quoting. It can also treat a Master's counsel as counsel, not as Church teaching.

## Pipeline

```bash
src/letters/ingest.sh "path/to/letters.zip"            # unzip, render pages, local OCR. No API calls.
python3 -I src/letters/add_to_docset.py --shards 6     # split the files into 6 docsets
src/letters/run_all.sh                                 # generate DGML for every docset at once, review quotations, index
```

`run_all.sh` ends with two steps you can also run alone:

```bash
uv run src/letters/review_quotes.py                    # check who speaks in every quotation
python3 -I src/letters/build_index.py                  # rebuild the index
python3 -I src/letters/build_skill.py                  # package the skill and the corpus pack
```

`run_all.sh` calls the Anthropic API and needs `ANTHROPIC_API_KEY` in `.env`. Run `src/letters/set_key.sh` to enter it without showing it on screen. A rerun skips letters that already have DGML, so it picks up only failures.

To generate one docset by hand: `src/letters/generate.sh letters-masters-op-3`. To rebuild the index alone: `python3 -I src/letters/build_index.py`.

### What `generate` does

1. **Transcription.** The model reads each page and writes its text as typed blocks: heading, paragraph, list, footnote. Grounding then checks every word against the page, so invented words would show. A faster `lines` mode copies text from the PDF instead, but here it dropped whole passages in 27 of 93 letters, so the scripts use text mode.
2. **Labeling.** The model gives each block and phrase a tag from `letters-schema.json`. The vocabulary is closed. Text that fits no tag stays in the tree as a plain `dg:chunk`, with its words intact.
3. **Grounding.** DGML matches every word back to its place on the page and records it in `dg:origin`.
4. **Links.** A final pass adds semantic links, such as a typed date value.

### Two checks after DGML

- **Quotations.** The labeler sees one block at a time, so it often cannot tell who is speaking. `review_quotes.py` gives Claude each quotation with its neighbouring paragraphs and the letter's footnotes. It returns the speaker, the category (Scripture, Magisterium, Dominican, other, unclear, or the author's own words), and the evidence. The index applies the correction and records the speaker, and the context pack shows it to the answering model. Each speaker carries its basis: named in the text, named in a footnote, or only recognized by the model.
- **Dates.** `letter-dates.json` holds dates a person read from letters the rules miss, with the evidence for each. Two letters print no date at all.

## The vocabulary

`letters-schema.json` holds 35 tags, each with a one-line description. The descriptions matter most: they are what the model matches text against.

Version 1 had 27 tags. Its labeler tagged quotations from Kafka and Augustine as magisterial, and every place a letter mentioned as its place of writing. The cause was missing tags: with no proper tag, the model used the nearest one. Version 2 adds `OtherAuthorQuotation`, `PlaceMentioned`, `MentionedDate`, and five structural tags, and it states each boundary in the description. See `docs/working-log.md` for the before and after.

## Querying

```bash
python3 src/letters/query.py letters
python3 src/letters/query.py search "study and preaching" --master Radcliffe
python3 src/letters/query.py concept --list
python3 src/letters/query.py concept ScriptureReference --value "Lk 1"
python3 src/letters/query.py context "What do the Masters say about itinerant preaching?" > pack.xml
python3 src/letters/query.py ask "What do the Masters say about itinerant preaching?"
```

`context` prints a self-contained pack. It holds instructions, the vocabulary in use, and the best passages as DGML, grouped by letter. Paste it into any model. `ask` sends it to Claude.

Search is BM25 over paragraph-level passages, with standard library Python only. No embeddings or vector database are needed for a corpus this size.

## Use in Claude

The method and the data are kept apart, so the data can change without touching what Claude has installed.

- **The method: `src/dgml-retrieval/`.** A skill that teaches Claude how to use any DGML corpus pack: find the pack's guide, map the question to tags, open the tag file, read the passage, cite it. It holds no tags, values, or counts. Upload `dist/dgml-retrieval.zip` once under Settings, Capabilities, Skills.
- **The data: a corpus pack.** `build_views.py` writes the letters as files laid out for lookup: a guide with fixed sections, a catalog, one file per tag that gathers every use grouped by speaker, person, place, or reference, and one file per letter with every passage's id, citation, role, speakers, and DGML. Wording that belongs to this corpus, such as the note that the letters are not magisterial teaching, lives in `corpus.json` and goes into the guide.

`build_skill.py` writes the skill and two copies of the pack:

- `dist/corpus/letters-of-the-masters/`: in folders, for a repository or Claude Code.
- `dist/letters-project/`: flat with readable names, for a Claude Project. Add it as project knowledge and paste `dist/letters-project-instructions.md` into the Project's instructions. If the pack sits in a GitHub repository, the Project can add it from GitHub and pick up each rebuild with Sync now.

When letters are added or corrected: generate their DGML, run `review_quotes.py` and `review_quotes.py --untagged` (each reviews only new letters), then `build_index.py` and `build_skill.py`, and sync or re-upload the pack. The skill stays as it is.

## The package to send

`build_package.py` builds `dist/package/Letters of the Masters - DGML package/` and a zip of it, to send to someone who already holds the letters:

- `Start here.pdf`: what is in the package, setup, and a demonstration in five questions with what a good answer contains.
- `DGML/`: the folder that sits beside the six Master folders. It is the same as in the Drive demo, without the PDFs.
- `Skill/`: the skill as a zip for Claude, as a folder for any agent that reads SKILL.md, and as plain instructions, full and short, for an assistant without skills.
- `For upload/`: the pack in its compact layout, a few large files, for an assistant that takes uploads.
- `For sharing/`: a two-page briefing and the two films.

The documents' sources are in `src/letters/package/`. Chrome prints them to PDF. Run it after `build_skill.py`.

For other systems, `data/index/passages.jsonl` holds every passage with its DGML, tags, speakers, and pages, ready to load into any retrieval pipeline.

## Outputs

The letters may be shared, but most of `data/` stays out of git because it is 284 MB, mostly page images, and the scripts rebuild it. `dist/` stays out too. Git holds a snapshot of the results as built on 9 November 2026: the index in `data/index/` (`letters.json`, `passages.jsonl`, `concepts.json`, `llms.txt`), the `DGML` folder in `letters/DGML/`, and the skill and upload files in `try-it/`. So `query.py` works on a fresh clone with no key and no build. In that snapshot, `mask_contacts.py` has replaced the email addresses the letters print with `[email removed]`. A rebuild brings them back, so run it again before committing one.

| Path | What it holds |
|---|---|
| `data/dgml-workspace/docsets/*/files/*/*.dgml.xml` | Full DGML, one file per letter |
| `data/dgml-workspace/docsets/*/full-schema.rnc` | The docset schema in RELAX NG Compact |
| `data/index/letters.json` | One record per letter: title, Master, term, date, pages |
| `data/index/passages.jsonl` | One record per passage, with section, pages, concepts, and DGML |
| `data/index/concepts.json` | Each concept, its description, and where each value occurs |
| `data/index/model/<id>.xml` | Each letter as model-ready DGML, layout attributes removed |
| `data/index/llms.txt` | A plain guide to the corpus for any model |

## Setup notes

- The DGML CLI is the reference implementation, [dgml-io/dgml](https://github.com/dgml-io/dgml). This pilot ran commit `4a8d725` on Python 3.13. Clone it beside this repository as `dgml`, or set `DGML_REPO`. `dgml.sh` wraps it. `uv` refuses a project path that contains a colon, so keep both checkouts on paths without one.
- The zip's file names lack the UTF-8 flag, so `unzip` fails on "Cadoré". `extract_zip.py` repairs them.
- DGML labels the documents of one run one at a time. Splitting the corpus into docsets and running them in parallel is what makes a large run fast.
- DGML refuses two files with the same name in one docset. Two Masters each wrote "The Rosary.pdf", so `add_to_docset.py` keeps same-named files in different docsets.
- The labels are a model's judgment, and so is the quotation review. Treat a speaker with basis "recognized" as a lead to verify, not a citation.
- DGML sends one thinking setting to both models. Sonnet 5.5 refuses "disabled" and Haiku 5.5 refuses "between_tools". So the full run uses Sonnet 5.5 for both passes.
