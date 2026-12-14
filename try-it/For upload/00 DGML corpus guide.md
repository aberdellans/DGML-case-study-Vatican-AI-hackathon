# DGML corpus guide: Letters of the Masters of the Order of Preachers

## About this corpus

Letters by six Masters of the Order of Preachers (the Dominicans) to the Order and the Dominican Family: Vincent de Couesnongle, Damian Byrne, Timothy Radcliffe, Carlos Azpiroz Costa, Bruno Cadoré, and Gerard Francisco Timoner III. The Order provided them for this pilot. 98 letters, 1975 to 2026, in 4470 citable passages, tagged with 36 tags. Built 2026-11-09 12:55 UTC. The pack is rebuilt as documents are added or corrected, so counts and values here are the current ones.

## Notes for answering

- These letters are the counsel of a religious superior to his Order. They are not magisterial teaching. When a Master quotes a pope or council, the quoted words carry that source's authority, not the Master's.
- Some letters are not all their signing Master's own words: a message from several Masters, parts written by other brothers, a commission's report the Master sends on, or the same text in several languages or in two letters. The catalog lists them under its notes on particular letters, and each letter's file repeats its note. When you compare Masters or count by author, allow for them, and use the catalog's word counts for how much each Master wrote.
- Some letters print no date. Say so rather than guessing one.
- Every pope is named Pope in speaker and person values, even one quoted as a Church Father, so popes quoted as Fathers sit under OtherAuthorQuotation with the title Pope.
- A model assigned the tags and a second pass checked the quotations. Words reported without quotation marks carry no quotation tag, so for "every" or "which" questions also check PersonReference or SaintOrBlessed and search the documents for the name.

## How the files are laid out

This copy is compact: the whole pack in a few large files, for an assistant that takes only a few uploaded files. The files are:

- `00 DGML corpus guide.md`: this guide.
- `01 Catalog.md`: every document with date, author, title, id, and original file.
- `02 Tags - frame, argument, and notes.md`: LetterTitle, LetterDate, PlaceOfWriting, ProtocolNumber, Addressees, Salutation, Signatory, SignatoryOffice, Valediction, ThematicSection, Introduction, Anecdote, HistoricalNarrative, Exhortation, ReflectionQuestion, Conclusion, Prayer, Blessing, WebReference.
- `03 Tags - sources and quotations.md`: ScriptureQuotation, ScriptureReference, MagisterialQuotation, ChurchDocumentReference, DominicanSourceQuotation, ConstitutionsReference, GeneralChapterReference, OtherAuthorQuotation, UnattributedQuotation.
- `04 Tags - people, places, and dates.md`: SaintOrBlessed, PersonReference, DominicanHouseOrEntity, PlaceMentioned, MentionedDate, AnniversaryOrJubilee.
- `05 Letters - Couesnongle, Byrne, Radcliffe.md`: 35 letters by Vincent de Couesnongle, Damian Byrne, Timothy Radcliffe, passage by passage.
- `06 Letters - Azpiroz Costa, Cadoré, Timoner.md`: 63 letters by Carlos A. Azpiroz Costa, Bruno Cadoré, Gerard Francisco Timoner III, passage by passage.
- `manifest.json`: build time, counts, and the file list.

In a tags file, each tag starts with a level-one heading of its name, such as `# MagisterialQuotation`. In a letters file, each letter starts with a level-one heading of its title, then its Original line. Search with the tag name and the value together, such as "MagisterialQuotation Pope Paul VI". Every entry and every passage carries its own citation, so a retrieved piece can be cited as it stands. Each document's Original line, and the catalog's Original PDF column, give the original file's path from the archive's top folder, so an answer can send the reader to the original itself.

## From question to tags

| The question | Tags |
|---|---|
| Which popes, councils, or Vatican offices are quoted | MagisterialQuotation. Popes quoted as Church Fathers, such as Gregory the Great, are under the Pope headings of OtherAuthorQuotation |
| Everything quoted from one person, such as Aquinas or Simone Weil | that speaker's heading in DominicanSourceQuotation, OtherAuthorQuotation, and MagisterialQuotation. Then PersonReference or SaintOrBlessed for words reported without quotation marks |
| What the Masters ask the brothers and sisters to do | Exhortation |
| Passages to preach or teach from on a theme | Exhortation and Conclusion, then the Reflection passages around them |
| Stories the Masters tell | Anecdote |
| The Order's history as the Masters tell it | HistoricalNarrative |
| Questions for a community or a retreat | ReflectionQuestion |
| Prayers and blessings | Prayer and Blessing |
| Where a Scripture verse is quoted or cited | ScriptureReference, headed by reference such as "Lk 1:38", and ScriptureQuotation |
| Saints, people, places, houses | SaintOrBlessed, PersonReference, PlaceMentioned, DominicanHouseOrEntity |
| Church documents, the Constitutions, General Chapters | ChurchDocumentReference, ConstitutionsReference, GeneralChapterReference |
| Anniversaries, jubilees, dates | AnniversaryOrJubilee and MentionedDate |
| How emphases differ across Masters or decades | the tag for the theme, since block tags are grouped by author and date. Use the catalog's word counts for how much each wrote, and its notes on particular letters |
| Which letters exist, by whom, when | the catalog |
| A topic no tag names | no tag: search the documents for the words |

## The tags

A **block** tag is the role of a whole paragraph; its tag file is grouped by author and date. An **inline** tag marks words inside a paragraph; its tag file is grouped by value. For quotation tags the value is the checked speaker.

### The document's frame: who, when, where

| Tag | Kind | Uses | Documents | Meaning |
|---|---|---|---|---|
| `LetterTitle` | block | 8 | 8 | The title of the letter as printed at its head |
| `LetterDate` | inline | 86 | 80 | The date of the letter itself, printed at its head or beside the signature. Never a date the body of the letter talks about |
| `PlaceOfWriting` | inline | 52 | 50 | Only the place where the letter itself was written or signed, printed beside its date, such as Santa Sabina, Rome. Never a place the letter talks about |
| `ProtocolNumber` | inline | 39 | 39 | The protocol number the General Curia assigned to the letter, such as Prot. 50/24/443 |
| `Addressees` | block | 33 | 29 | The people the letter is addressed to, such as the whole Order, the Dominican Family, the nuns, the laity, or brothers in formation |
| `Salutation` | block | 53 | 45 | The opening greeting to the readers, such as Dear Brothers and Sisters |
| `Signatory` | inline | 92 | 87 | The name of the Master of the Order who signs the letter, as printed |
| `SignatoryOffice` | inline | 56 | 53 | The office the signer holds, such as Master of the Order or Prior Provincial |
| `Valediction` | block | 35 | 35 | The closing phrase before the signature, such as Your brother in Saint Dominic |

### The shape of the argument

| Tag | Kind | Uses | Documents | Meaning |
|---|---|---|---|---|
| `ThematicSection` | block | 39 | 7 | A major division of the letter under its own heading: the heading and everything below it until the next heading of the same level |
| `Introduction` | block | 176 | 92 | The opening part of the letter that states its occasion and purpose |
| `Reflection` | block | 2004 | 94 | An ordinary body paragraph of the author's own teaching, reflection, or argument, when it is not an introduction, conclusion, exhortation, anecdote, historical narrative, or prayer No tag file: read it in the documents. |
| `Anecdote` | block | 178 | 38 | A short story from the author's own experience or a particular encounter, such as a visit to a community or a conversation with a brother |
| `HistoricalNarrative` | block | 277 | 65 | A passage that recounts the history of the Order, the Church, or a person, such as how Saint Dominic founded the first community |
| `Exhortation` | block | 300 | 78 | A direct call to the readers to act, change, or persevere |
| `ReflectionQuestion` | block | 82 | 24 | A question the letter puts to its readers for reflection or community discussion, often in a list |
| `Conclusion` | block | 130 | 80 | The closing part of the letter that draws its themes together before the valediction |
| `Prayer` | block | 46 | 16 | The text of a prayer offered or proposed in the letter |
| `Blessing` | block | 23 | 18 | A blessing the author gives to the readers |

### Sources and quotations

| Tag | Kind | Uses | Documents | Meaning |
|---|---|---|---|---|
| `ScriptureQuotation` | inline | 282 | 57 | Words of Sacred Scripture quoted in the letter |
| `ScriptureReference` | inline | 422 | 63 | A citation of a biblical book, chapter, and verse, such as Lk 1:38 |
| `MagisterialQuotation` | inline | 133 | 41 | Words quoted from the Magisterium of the Catholic Church only: a pope, an ecumenical council, a synod of bishops, a Vatican dicastery or congregation, or a Catholic bishop or bishops' conference teaching as such. Never a Church Father, theologian, Dominican, writer, leader of another Church, or other author |
| `ChurchDocumentReference` | inline | 160 | 48 | A citation of a papal, conciliar, synodal, or curial document, often with a paragraph number, including abbreviated forms, such as Evangelii Nuntiandi 41, E.N. 41, LG 12, or GS 22. Not the Acts of a General Chapter |
| `DominicanSourceQuotation` | inline | 421 | 66 | Words quoted from a Dominican source: the Constitutions, the Acts of a General Chapter, or a Dominican saint, friar, nun, or theologian, such as Jordan of Saxony, Catherine of Siena, or Yves Congar |
| `ConstitutionsReference` | inline | 141 | 35 | A citation of the Book of Constitutions and Ordinations of the Order of Preachers, usually LCO with a number |
| `GeneralChapterReference` | inline | 179 | 37 | A reference to a General Chapter of the Order or its Acts, named by its place and usually its year, including a citation of its Acts by number, such as Bogota 2007, the Chapter of Providence, or Oakland 109. Not a city or house mentioned for another reason |
| `OtherAuthorQuotation` | inline | 176 | 45 | Words quoted from an author who is not Scripture, the Magisterium, or a Dominican, such as a Church Father, a non-Dominican theologian, a leader of another Church, a poet, or a novelist |
| `UnattributedQuotation` | inline | 26 | 16 | Words quoted in the letter when neither the text nor its footnotes say whose they are |

### People, places, and dates

| Tag | Kind | Uses | Documents | Meaning |
|---|---|---|---|---|
| `SaintOrBlessed` | inline | 339 | 66 | A saint or blessed named in the letter, such as Saint Dominic or Saint Catherine of Siena |
| `PersonReference` | inline | 483 | 71 | A named person who is not a saint or blessed, such as a pope, theologian, writer, or friar |
| `DominicanHouseOrEntity` | inline | 62 | 27 | A convent, monastery, province, vicariate, or other entity of the Order named in the letter |
| `PlaceMentioned` | inline | 331 | 66 | A city, country, region, or site the letter talks about, such as Rwanda, Calcutta, or Fanjeaux. Not the place where the letter was written |
| `MentionedDate` | inline | 257 | 69 | A date or year the body of the letter talks about, such as the year of an event or a General Chapter. Not the letter's own date |
| `AnniversaryOrJubilee` | inline | 31 | 19 | A centenary, jubilee, or anniversary the letter marks or mentions |

### Notes

| Tag | Kind | Uses | Documents | Meaning |
|---|---|---|---|---|
| `Footnote` | block | 434 | 35 | A note printed at the foot of a page or the end of the letter No tag file: read it in the documents. |
| `WebReference` | inline | 34 | 20 | A web address cited in the letter |

## Reading a passage

In a document file each passage looks like this:

```
### jdklbjyqlbvx:0008 | Radcliffe, The Wellspring of Hope ..., 21 November 1995, p. 2 | Reflection
Section: <the headings above it>
Quotations: Simone Weil (OtherAuthorQuotation, named in the text)
<docset:Reflection>... <docset:OtherAuthorQuotation>the words</docset:OtherAuthorQuotation> ...</docset:Reflection>
```

`docset:` is the namespace http://dgml.io/catholic-digital-commons/LettersOfTheMastersOfTheOrder. `dg:chunk` marks text no tag fits. `dg:value` gives a normalized value, for a date or a reference.
