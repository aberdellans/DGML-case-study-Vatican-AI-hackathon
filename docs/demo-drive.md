# Demo: the letters in Google Drive

An institution's archive already sits in Google Drive. DGML adds one folder beside it. Claude, with the Google Drive connector and the `dgml-retrieval` skill, answers from that folder with exact quotations, pages, and the original PDF.

The Drive folder is named `Dominican Order Letters`. It is a private folder, so its link is not given here. `letters/` in this repository mirrors it.

```text
Dominican Order Letters/
├── Bro. Vincent de Couesnongle, OP (1974-1983)/   the original PDFs, untouched
├── ... five more Master folders (98 PDFs in all)
└── DGML/                                          everything DGML added
    ├── README.md            for the archivist
    ├── Corpus pack/         what Claude reads: guide, catalog, tags, documents, manifest
    ├── Letters in DGML/     one .dgml.xml per letter, named after its PDF
    └── Schema and review/   vocabulary, grammar, quotation review, letter dates
```

## Setup

1. In claude.ai, turn on the Google Drive connector.
2. Upload `try-it/dgml-retrieval.zip` once, under Settings > Capabilities > Skills. Turn it on.
3. Open a new chat. No Project and no attached files.
4. Have the Drive folder open in a second tab, to show the archive and to open a cited PDF.

Rebuild what goes in Drive with:

```bash
python3 -I src/letters/build_index.py
python3 -I src/letters/build_skill.py
python3 -I src/letters/stage_drive.py
```

Then drag the contents of `dist/drive/Dominican Order Letters/` into the Drive folder.

## The questions

Ask them in this order. Each one shows something different.

### 1. "Which popes do the Masters of the Order quote, and which do they only mention?"

Shows tags first, then a second pass.

A good answer:

- Searches Drive for "DGML corpus guide", reads it, then opens `tags/MagisterialQuotation.md`.
- Lists the popes quoted: Paul VI, John Paul II, Benedict XVI, Francis, Leo XIV, Pius XI, Pius XII, Honorius III, Gregory IX, Gregory the Great, and Leo the Great.
- Adds John XXIII, found through PersonReference: Radcliffe, *Mission to a Runaway World*, 2002, p. 3, "I am Joseph, your brother". The quotation is too short to carry a quotation tag.
- Lists popes only mentioned, such as Innocent III, Leo XIII, and Pius V.
- Cites each with author, letter, date, and page.

### 2. "Find every quotation of Simone Weil in the letters."

Shows the speaker check.

A good answer gives two, both in Radcliffe's *The Wellspring of Hope*, 21 November 1995, pp. 2 and 3. One opens "The intelligence can only be led by desire". Both name her in the text. It can point to the PDF: `Bro. Timothy Radcliffe, OP (1992-2001)/The Wellspring of Hope - Study and the Annunciation.pdf`.

### 3. "What has a Master of the Order written about artificial intelligence?"

Shows that the answer says whose words they are, and stays inside the letters.

A good answer gives one passage: Timoner's letter of 2 August 2025 endorsing the study on cooperator brothers, p. 10. It says the words come from the Theological Commission's report that Timoner sent with the letter, not from Timoner himself. It does not stretch further than that one passage.

### 4. Open the source

Click the PDF the answer named in the Drive tab, and turn to the cited page. The words are there.

## How a new letter flows through

Drop the PDF in its Master's folder, run the pipeline, and `DGML/` updates. The skill never changes.

## Checked through the connector

On 7 November at 14:30, through the Google Drive connector alone:

- A search for "DGML corpus guide" finds `guide.md` first. It arrives as `text/markdown`, not converted to a Google Doc.
- Large files arrive whole. `tags/DominicanSourceQuotation.md`, 306 KB, came back with all 1,271 lines. So the tag files are not split.
- Popes: `tags/MagisterialQuotation.md` gives Paul VI, John Paul II, Benedict XVI, Francis, Leo XIV, Pius XI, Pius XII, Honorius III, and Gregory IX. `tags/OtherAuthorQuotation.md` adds Gregory the Great (Timoner, 2026, pp. 9, 16, 16-17) and Leo the Great (Timoner, 2026, p. 1). `tags/PersonReference.md` gives John XXIII in Radcliffe, *Mission to a Runaway World*, 2002, p. 3.
- Simone Weil: two entries under `## Simone Weil` in `tags/OtherAuthorQuotation.md`, passages `jdklbjyqlbvx:0008` (p. 2) and `jdklbjyqlbvx:0012` (p. 3).
- Artificial intelligence: a Drive full-text search finds `documents/k9l7qs803okw.md`. The passage is `k9l7qs803okw:0064`, p. 10, under the section "II. THE REPORT".

A large tag file costs up to about 80,000 tokens to read. Question 1 reads three of them, so allow a minute or two.

## If something fails

- Claude does not find the guide: ask "Search my Drive for the DGML corpus guide" first.
- The connector is slow or down: show the folder in Drive, and read out the results above.
