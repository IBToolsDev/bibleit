# The files that come with the app

Each file is unchanged, as its publisher made it. We took them in December 2026.

| File | From | `sha256sum` |
| --- | --- | --- |
| `eng-kjv2006_usfm.zip` | `https://ebible.org/Scriptures/eng-kjv2006_usfm.zip` | `78f16ccdd16a03866285e103a0bb147480efaab6466d345e6de26a6cf0486d92` |
| `engbsb_usfm.zip` | `https://ebible.org/Scriptures/engbsb_usfm.zip` | `6afa872ce853160e8ef3b7c8f7a18fcaf37ee1de97ec1dd1fab272275e860564` |
| `cross-references.zip` | `https://a.openbible.info/data/cross-references.zip` | `3885875828b7211fe31c3f7a08fe310a4b866e21a1a534c492b37c4882e72358` |
| `topic-scores.zip` | `https://a.openbible.info/data/topic-scores.zip` | `e3df8e93b1b82f30f9eedf2367948cf1815a5aa4ed5ef7d0fbebffce9f8d27a2` |
| `tyndale_open-studynotes.zip` | `https://tyndaleopenresources.com/wp-content/themes/tyndale-openresources/files/tyndale_open-studynotes.zip` | `7b4d5ae088449d5a6925170c4b89b978acee2f78f73dc6b8a278fa948a7e8498` |
| `aquifer-open-bible-dictionary.zip` | `https://github.com/BibleAquifer/AquiferOpenBibleDictionary/releases/download/v2026-12-18/English-json.zip` | `15343ae3000f64209b9fe04af8dce11f2fa77bd9536a89123eef82e7b9b39cfc` |
| `StrongsGreekDictionaryXML_1.4.zip` | `https://raw.githubusercontent.com/openscriptures/strongs/0acd2f251c2d35ff8db2dece4e0593979d3ac223/greek/StrongsGreekDictionaryXML_1.4.zip` | `fe91d26bf97d9c6d5ccf4384a580543a2dea46ee4383ccd984c612ab78439d1e` |
| `HebrewStrong.xml` | `https://raw.githubusercontent.com/openscriptures/HebrewLexicon/21c9add13bc727d3a951361778e97e3ff7afd1ce/HebrewStrong.xml` | `a628f4f89f8bdaf2483fd3faf1abc8653cc6717758dfc9f24beb7571d9bdd0c4` |
| `dodson.csv` | `https://raw.githubusercontent.com/biblicalhumanities/Dodson-Greek-Lexicon/74f70358d4acfaf2f980bf2feb58ab7115cbbcbc/dodson.csv` | `46951bf82c40ed35caa8557db190a828b744e305e9619d9451ea5690a90d7101` |

`eng-kjv2006_usfm.zip` is the King James Version in the text of 1769, in the format USFM, without the Apocrypha. eBible.org made this file, with thanks to the CrossWire Bible Society. The text is in the public domain. In the United Kingdom the Crown holds the right to print it, so whoever prints it there or brings printed copies there needs permission. The file `copr.htm` in the zip says more. It also says "with Strong's numbers added. Public Domain": these numbers join the words of the KJV to the next three files.

`engbsb_usfm.zip` is the Berean Standard Bible in the edition of December 7, 2026, in the format USFM. eBible.org made this file from the text of BSB Publishing. The text is in the public domain, as `copr.htm` in the zip says.

`cross-references.zip` holds the [cross-references of openbible.info](https://www.openbible.info/labs/cross-references/), under the license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app shows the best 20 passages of each verse and leaves out those with less than one vote, so its credit says "shortened".

`topic-scores.zip` holds the [topics of openbible.info](https://www.openbible.info/topics/), as they were on December 28, 2026, under the license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Visitors of that website typed the names and voted for the passages. The app leaves out the names in `../topics_left_out.json`, which says why, and the shorter one of two topics with the same words, such as "self control" and "self-control". It writes the names with capital letters, and changes no passage and no order.

`tyndale_open-studynotes.zip` holds the [Tyndale Open Study Notes](https://tyndaleopenresources.com/), release 1.25, © 2022 Tyndale House Publishers, under the license [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The app shows the notes, the articles on themes and people, and the introductions of the books. It leaves out the short summaries of the introductions, and does not repeat the reference or the title at the start of a text. A reference becomes a link into the Bible of the reader, a link from one note to another stays as words, and the look of the text is ours.

`aquifer-open-bible-dictionary.zip` is the file `English-json.zip` of the [Aquifer Open Bible Dictionary](https://github.com/BibleAquifer/AquiferOpenBibleDictionary), release v2026-12-18, under a name that says what it is. It is © 2026 Mission Mutual, who made it from the Tyndale Open Bible Dictionary, © 2023 Tyndale House Publishers. Both have the license [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The app does not repeat the title at the start of an article, makes links of the references and of the names of other articles, and leaves out where an article helps with a book that is not in our Bibles, such as Tobit. The list of headings at the start of a long article stays as words without links.

`StrongsGreekDictionaryXML_1.4.zip` holds the Greek dictionary of James Strong from 1890, in the XML file by Ulrik Petersen. The file says "Public Domain -- Copy Freely". The app does not use the JSON files in the same repository, because they have another license. It shows the first form of each word and leaves out other forms that stand before the origin of the word. A reference such as `<strongsref language="GREEK" strongs="25"/>` becomes the number G25. The file has no word for 101 numbers ("Not Used"), so they have no entry. Six references name one of these or a number that the dictionary does not have, and they are no links.

`HebrewStrong.xml` holds Strong's Hebrew dictionary, with corrections by the [Open Scriptures Hebrew Bible Project](https://github.com/openscriptures/HebrewLexicon). Its notice: "These files are released under the Creative Commons Attribution 4.0 International license. The actual text of Brown, Driver, Briggs and Strong's Hebrew dictionary remain in the public domain. For attribution purposes, credit the Open Scriptures Hebrew Bible Project." The license is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app writes a reference such as 433 as H433 and leaves out the notes that say what the project corrected.

`dodson.csv` is the Greek lexicon of John Jeffrey Dodson from 2010, in the file by Ulrik Sandborg-Petersen and the Biblical Humanities project. Its notice: "This lexicon, in all of its forms, is in the public domain." The app takes the longer meaning of each word from it. The Greek words come from Strong's dictionary, because this file writes them with Latin letters.

The two CC BY-SA licenses ask that whoever passes on a changed text does so under the same license. The words of these texts stay as they are.

## The Hebrew and Greek text word by word

These files are not here. They say: "Please do not post copies of this data file elsewhere, so that this remains the single up-to-date source". So each site gets them from the [repository of STEPBible](https://github.com/STEPBible/STEPBible-Data), always the version of November 2, 2026. `bibleit/library/interlinear.py` has the address and the `sha256sum` of each one, and takes no other file.

They hold the Hebrew and Aramaic Old Testament (TAHOT) and the Greek New Testament (TAGNT) with the meaning and the form of each word, and the explanation of these forms (TEHMC and TEGMC). STEPBible.org made them, based on work at Tyndale House, Cambridge, under the license [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It asks for these names, a link to `STEPBible.github.io/STEPBible-Data` and a note of what we changed:

- The app shows two of the Greek texts in the file: the one behind the KJV (the Textus Receptus, and the words that the file gives for the KJV itself), and NA27. The words of other editions, the differences in spelling and the shorter ending of Mark are left out. In about 100 of the 7,957 verses, the words of the Textus Receptus can stand in another order than in a printed one.
- Of the Hebrew, 152 words are left out that no Hebrew text has. The file put them back from the old Greek translation.
- A meaning loses its signs, and words that a translation does not need, such as `<the>`. The explanation of a form loses its capitals. The syllables of a Hebrew word have a hyphen between them.
- The word for "I know" has the number G1492, as in Strong's dictionary, and not G6063.
- Every verse has its number in the KJV, and the title of a psalm is verse 0. In two places the words of the KJV are divided in another way than the file: the end of 1 Samuel 19:1 is in verse 2 of the KJV, and "thefts" and "adulteries" change places between Mark 7:21 and 7:22.
- The last verse of the 14 letters from Romans to Hebrews also has the old note of the Textus Receptus about where the letter was written. The KJV has it below the last verse.
