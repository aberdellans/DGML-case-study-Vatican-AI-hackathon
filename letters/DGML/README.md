# DGML

This folder holds what DGML added to the archive "Dominican Order Letters". The six Master folders beside it hold the original PDFs: 98 letters of the Masters of the Order of Preachers, 1975 to 2026. Nothing in them was changed.

[DGML](https://github.com/dgml-io/dgml-spec), the Document Graph Markup Language, is an open XML format for documents. It marks what each part of a text is: a title, a story, an exhortation, a quotation and who speaks it, a Scripture reference, a saint, a place, a date. Every passage keeps its page.

## What is here

- `Corpus pack/` is what Claude reads.
  - `guide.md` explains the corpus and its tags. Claude reads it first.
  - `catalog.md` lists every letter with its date, author, title, words, languages, and the path of its original PDF. Its notes name the letters that hold others' words or repeat text.
  - `tags/` holds one file per tag, such as every quotation of a pope, each entry with its citation.
  - `documents/` holds one file per letter, passage by passage.
  - `manifest.json` gives the build time, the counts, and the file list.
- `Letters in DGML/` holds each letter as DGML. Each file sits in the same Master folder as its PDF and has the same name, ending in `.dgml.xml`.
- `Schema and review/` holds the records behind the tags.
  - `vocabulary.json` names and defines the tags.
  - `dgml-schema.rnc` is the grammar the DGML files follow.
  - `quote-review.json` records who speaks in each quotation, as a second pass checked it.
  - `letter-dates.json` records dates read from the letters' text, for letters whose file name gives none.

## How it was made

1. DGML read each PDF page and wrote its text as DGML. Each word was checked against the page.
2. A model tagged each passage from the vocabulary.
3. A second pass checked the speaker of every quotation and tagged quotations the first pass missed.
4. A script wrote the corpus pack from the DGML. Every entry in it carries its citation: author, title, date, page, and passage id.

A model assigned the tags. They are precise but not complete. Before you rely on a quotation, open the PDF at the cited page.

## How to use it with an AI assistant

With Claude:

1. Turn on the Google Drive connector, or the connector for wherever this archive is kept.
2. Upload the `dgml-retrieval` skill once, under Settings > Capabilities > Skills.
3. Start a new chat and ask, for example, "Which popes do the Masters quote?"

Claude searches the drive for "DGML corpus guide", reads the guide, opens the tag files the question needs, and answers with exact quotations and page citations. It names the original PDF, so you can open the page yourself.

With another assistant, give it access to this folder and add the same skill, if it reads skills in the SKILL.md format. If it does not, paste the skill's instructions into its custom instructions. The skill knows only the method. Everything about these letters is in this folder.

## How it is kept current

1. Put a new letter's PDF in its Master's folder.
2. Run the DGML pipeline. It writes the new letter's DGML and rebuilds this folder.
3. Replace the contents of this `DGML` folder with the new build.

The skill never changes. Only this folder does.

Built 2026-11-09 12:55 UTC.
