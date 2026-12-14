# DGML case study: Vatican AI hackathon

A case study of DGML on 98 letters of six Masters of the Order of Preachers. The project won the hackathon at the Builders AI Forum in Rome on 7 November 2026. The GitHub repository is `DGML-case-study-Vatican-AI-hackathon`. The README is the case study. `docs/evaluation.md` holds the evidence, and `docs/working-log.md` is the log the figures come from.

## Rules

- **Every number has a record.** State a figure only if it is in `data/index/`, `evaluation/`, `letters/DGML/`, or the working log. Say which. If a figure is an estimate, say so.
- **Do not overclaim.** The tests are demonstrations on a handful of questions. Keep the limits beside the results.
- **Never invent a citation.** Cite a letter by author, title, date, page, and passage id, as the corpus pack gives them.
- **Quote the letters in short phrases only.** The Order provided them for this pilot. Nothing here grants rights in their text.
- **The letters are counsel, not magisterial teaching.** When a Master quotes a pope or a council, the words carry that source's authority, not the Master's.
- **Secrets stay in `.env`.** Never commit keys or tokens. `.env.example` lists the names only.
- **Email addresses stay masked.** The letters print contact addresses. Git holds them as `[email removed]`. After any rebuild, run `python3 -I src/letters/mask_contacts.py`, then `--check`, before you commit.
- **Voice.** Plain, declarative, short sentences. No em dashes. No filler. Warm, never scolding. This applies to docs, code comments, and commit messages.

## Layout

```text
README.md             the case study
docs/                 evaluation, working log, Drive demonstration, briefing
letters/DGML/         what DGML added to the archive: corpus pack, letters in DGML, schema and review
data/index/           the index query.py reads (in git). The rest of data/ is a build folder
try-it/               skill zip, plain instructions, the pack in eight files, the guide with questions
src/letters/          the pipeline. Its README has every command
src/dgml-retrieval/   the retrieval skill, method only
evaluation/           pilot output, saved comparison runs, grounding and cost figures
demo/                 two motion graphics with stills and video
```

`data/` and `dist/` hold the working files and builds. Git ignores them, except the four index files.

## Commands

```bash
python3 src/letters/query.py letters                      # no key needed
python3 src/letters/query.py find MagisterialQuotation --value "Paul VI"
python3 -I src/letters/build_index.py                     # rebuild the index from data/dgml-workspace
python3 -I src/letters/build_skill.py                     # rebuild the corpus pack and the skill zip in dist/
python3 -I src/letters/build_package.py                   # rebuild the package in dist/package
```

After a rebuild, copy the new `DGML` folder from `dist/package/` over `letters/DGML/`, and the skill and upload files over `try-it/`, so git holds the build the README describes. Then mask the addresses:

```bash
python3 -I src/letters/mask_contacts.py                   # replace email addresses in the published files
python3 -I src/letters/mask_contacts.py --check           # exit 1 if one remains
```

Run repo Python with `python3 -I`. The code, skill, and docs are under Apache-2.0. The letters' text is not. See `NOTICE`.
