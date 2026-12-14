---
name: dgml-retrieval
description: How to find, retrieve, cite, and reason from document collections prepared with DGML (Document Graph Markup Language), where every passage is tagged with what it is and every quotation carries its checked speaker. A DGML corpus pack usually sits in a DGML folder beside the original documents. It has a file titled "DGML corpus guide", tag files that gather every use of a tag, and document files whose passages carry ids, citations, and the original file. Use this skill whenever such a pack is in the conversation, in uploaded or project files, in a connected drive, or in a folder, and whenever the user asks about an archive or collection prepared with DGML. Typical questions ask who is quoted, what was said on a topic, how emphases changed over time or between authors, or where a passage sits in the originals. Use it even when the user does not say "DGML".
---

# Retrieving from DGML corpora

DGML turns documents into XML in which every element says what a piece of text is. A closed vocabulary of tags marks the role of each paragraph, such as an exhortation, a story, or a reflection. It also marks what sits inside a paragraph: a quotation and its speaker, a reference, a person, a place, a date. A **corpus pack** writes that work out as plain files you can read or search directly, so nothing has to be computed when a question comes in.

This skill teaches the method. It holds no data. Each pack carries its own guide, which gives the current tags, counts, values, and notes. Packs change as documents are added and corrected, so read what you need from the pack each time, never from memory.

## 1. Find the pack and read its guide

Look for a file titled **DGML corpus guide**:

- in a connected drive, such as Google Drive, OneDrive, or SharePoint: search the files for "DGML corpus guide". Packs usually sit in a `DGML` folder beside the original documents, as `DGML/Corpus pack/guide.md`;
- in uploaded files, project knowledge, or a knowledge base: search for "DGML corpus guide", or open `00 DGML corpus guide.md`;
- in a folder or repository: `guide.md` at the pack's root.

If you find no guide, ask the user where the DGML folder is, or to attach the guide. Never answer as if you had read a pack you have not found.

Read the guide once per conversation. Every guide has the same sections:

| Section | What it gives you |
|---|---|
| About this corpus | What the documents are, how many, and when the pack was built |
| Notes for answering | Rules the corpus owner sets, such as how much authority the documents carry. Follow them |
| How the files are laid out | File names in this copy of the pack |
| From question to tags | Which tags answer which kinds of question |
| The tags | Every tag with its kind, count, and meaning |
| Reading a passage | What a passage looks like |

A pack comes in one of three layouts, and the guide says which. **Folders** has one file per tag and per document. **Flat** has the same files with readable names in one folder. **Compact** combines the tags and the documents into a few large files, with each tag and each document under its own level-one heading. Wherever this skill says "tag file", read "the tag's file, or its section in a compact pack".

If several packs are present, read each guide and use the one the question is about.

## 2. Retrieve in this order

1. **Tags first.** Map the question to tags with the guide's "From question to tags" table, then open the tag file.
   - An **inline** tag file is grouped under `## <value>` headings: the speaker, person, place, or reference. The top of the file lists every value with its count, which often answers "who" or "how often" by itself.
   - A **block** tag file holds whole paragraphs of one role, grouped by author and date.
   - Every entry carries the tag, value, citation, and passage id.
2. **Then the passage, only if you need it.** Tag entries show the tagged words in context, which is often enough to quote. For the whole passage or its neighbours, find the passage id in its document and read the few lines after it. The document id is the part of the passage id before the colon. Read a whole document only when the question is about that document.
3. **Words last.** For a topic no tag names, search the documents for the words. A drive's own full-text search works well for this.

Search inside large tag files rather than reading them from the top. Look for the heading, such as `## Pope`, or for a name.

When your tool retrieves pieces by search, as in uploaded files, project knowledge, or a knowledge base, search with the tag name and the value together, such as "MagisterialQuotation Pope Paul VI" or "Anecdote itinerant preaching". Each passage and entry carries its own citation, so a retrieved piece can be cited as it stands.

**For "every" or "which" questions, make a second pass.** Tags are assigned by a model. They are precise but not complete, and words reported without quotation marks never carry a quotation tag. After the tag lookup, look the person up in the person tags the guide names, and search the documents for the name. Add what the tags missed.

## 3. Read the DGML

- In a passage, the outer element is the passage's role and inner elements mark what sits inside it. `docset:` tags come from the corpus vocabulary, and `dg:chunk` marks text no tag fits.
- `dg:value` gives a normalized value, such as a date or a reference. `dg:itemprop` and `dg:href` link an element to another, such as a quotation to the note that cites it.
- A `Quotations:` line above a passage names each quotation's speaker and the basis: named in the text, named in a footnote, or recognized by the reviewing model only.

## 4. Reason across documents

Some questions need more than a lookup. They ask how an emphasis changed over time, how two authors differ, what the documents teach on a theme, or how often something comes up. Work from evidence.

1. **Gather across the whole corpus.** Block tag files are grouped by author and date, which makes change over time and differences between authors easy to see. Use the catalog for who wrote what, when, and how much.
2. **Check who wrote what.** A document can hold others' words: sections by other authors, a report it sends on, or the same text in several languages. Its tags still count under the document's author. Read the guide's notes and the catalog's notes before you credit words or counts to an author.
3. **Lay out the evidence before you conclude.** For each author or period, note the passages that bear on the question, with their citations. Allow for how much each author wrote, and for how many documents touch the theme, so that a silence is not over-read.
4. **Then draw the inference, and mark it as yours.** Say first what the documents state, then what you conclude from them. Give the passages each point rests on.
5. **Read counts for what they are.** A tag count counts tagged uses, not every mention. Write "tagged 12 times in 5 documents", not "mentioned 12 times".
6. **Keep quoted words with their speaker.** When an author quotes someone, the words show what the author chose to cite. They are not the author's own words. Say so when it matters.

## 5. Answer

- **Cite every claim** with the document, its author, its date, and the page, plus the passage id, as the entry or passage header gives them.
- **Point to the original.** The catalog and each document give the original file's path. Name it with the page, so the reader can open the source and check.
- **Quote exactly.** Copy the words as the passage shows them. Context in a tag entry may be cut, marked "...", so quote whole sentences or mark the cut. Never join pieces of different sentences into one quotation.
- **Say whose words they are.** Documents often quote others. Give the speaker. Treat "recognized by the reviewing model only" as a lead to verify, and say so. When the speaker is unclear, say so.
- **Follow the guide's notes for answering.**
- **Stay inside the corpus.** Answer from what the pack says. If it does not address the question, say so plainly rather than filling the gap from general knowledge.
- **Check before you say "never".** Before saying the corpus never quotes or mentions someone, check the person tags and search the documents.
