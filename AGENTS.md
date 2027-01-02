# AGENTS.md

Notes for anyone, person or agent, who changes Bibleit. `README.md` says what the app is for. This file
holds the rules that you can't see in a diff. When you break one, nothing fails right away. So read it before
you add a doctype, a field, a hook, an endpoint or a page.

Bibleit is a [Frappe](https://frappe.io/framework) app for reading, studying and learning the Bible. The
Python package is `bibleit`, and the name of every doctype starts with "Bit ". Work on it has just started:
a site manager adds the KJV, the BSB, the cross-references, topics, study notes, a dictionary and the Hebrew and
Greek words, and everyone reads at `/read`.

## Where things are

| Path | What it holds |
| --- | --- |
| `bibleit/bibleit/doctype/` | The doctypes. Bit Work is a Bible or what helps to study it (`kind`: Cross-references, Topics, Study notes, Dictionary, Words or Word by word), Bit Part one chapter, article or topic of it, Bit Plan a reading plan, and Bit Settings has the choices for the whole site. |
| `bibleit/passages.py`, `frontend/src/data/passages.ts` | Read and write a passage. See [Passages](#passages). |
| `bibleit/library/` | The Bibles: `can_read` says who may read one. `usfm.py` makes the HTML of each chapter from a Bible file, `words.py` reads the words of a verse out of it, and `search.py` finds them. `cross_references.py` reads the lists of related passages, `topics.py` the topics, `study_notes.py` and `dictionary.py` read the notes and articles, `strongs.py` reads the numbers behind the words of the KJV and their dictionaries, and `study.py` writes the HTML and the lists. `interlinear.py` reads the Hebrew and Greek text word by word. `importer.py` loads each kind in a background job, and `names.py` finds the passage that a person types. |
| `bibleit/library/catalog.json`, `bibleit/library/texts/` | What a site can add, and the files, unchanged and with a notice. So far the KJV, the BSB (Berean Standard Bible), the cross-references and the topics of openbible.info, the Tyndale Open Study Notes, the Aquifer Open Bible Dictionary, the Hebrew and Greek words of the KJV, and the Hebrew and Greek text of STEPBible, whose files each site gets itself. |
| `bibleit/www/read.py`, `bibleit/templates/read/` | The page `/read` and every address under it, with the words in it, also for whoever has no JavaScript. |
| `bibleit/plans/` | The reading plans that come with the app, and what a person reads next. See [Reading plans](#reading-plans). |
| `bibleit/jobs/` | `reminders.py`: the email that a reading waits, looked at each hour. |
| `frontend/` | The app that takes over that page: Vue and Frappe UI. See [The app](#the-app). |
| `bibleit/locale/`, `bibleit/gettext_extractors.py` | The app in other languages, and how Frappe finds its texts. See [Words](#words). |
| `bibleit/translations/en.csv` | The plain name of each doctype, because nobody knows what a Bit Work is. |
| `bibleit/dock/`, `bibleit/bibleit/sidebar/`, `bibleit/bibleit/workspace/` | The place of Bibleit in the desk. |
| `bibleit/__init__.py` | The version, and `MANUAL_URL`, the address of the manual. |
| `bibleit/api/` | `permission.py`: who has the tile on the Apps screen. `boot.py`: what the app needs to start. `library.py`: the chapters, articles and topics for the app, and what the window Add Bibles calls. `member.py`: whose session this is, where the person stopped, and the hour of their reminder. `mine.py`: what changed in a person's own records. `plans.py`: the plans, and how far the person is in each. |
| `bibleit/private.py`, `frontend/src/data/phone.ts` | The records that only their owner gets, and their copy on the phone. See [Private records](#private-records). |
| `bibleit/setup/` | `sample_data.py` makes a family, a class and a reader who are all made up, and removes them again. `uninstall.py` removes what Frappe's uninstall leaves behind. |
| `docs/screenshots.py` | Takes the pictures of the manual into `bibleit/public/manual/`, and whole screens into `docs/assets/screenshots/`. |
| `bibleit/tests/` | `test_files.py` checks every file of the repository, and `test_manual.py` checks `manual/`. |
| `manual/` | The user manual, in the format that Frappe Wiki syncs from a repository. |
| `scripts/` | Commands for developers. |

## Rules

- **Bibleit works alone.** It needs Frappe and nothing else. No code asks whether another app is on the site,
  imports one, or names a role or a field of one.
- **A passage is text with the USFM code of its book:** `JHN.3`, `MRK.4-6`, `JHN.3.16`, `JHN.3.16-18` or
  `ACT.7.54-8.3`. It stays in one book. Write it this way in every address and record, never in a second way.
- **Only `library.can_read(work, user)` decides who reads a Bible.** Readers have no right to Bit Work or Bit Part,
  so every endpoint and page asks it first. It looks at `version`, because a Bible can be read from its first load on,
  also while a newer text is on its way, and at `who_can_read`.
- **A Bible for signed-in people does not exist for a guest.** The answer is the one for a code that nobody has, and no
  start data, page or error names it. It leaves the phone at sign-out (`deleteForGuest`) and when the start data no
  longer has it (`deleteGone`). An ended session asks for new start data, and every other window follows the kept one.
  So no words of a Bible stay on a phone anywhere but in `data/library.ts`.
- **The code of a Bible never changes.** It is the name of the Bit Work and part of every address. `kjv` is
  eBible's `eng-kjv2006` on every site, and `bsb` its `engbsb`.
- **The words of a Bible never change.** Code that reads a Bible file changes its form and never its words. Many
  names of Bibles belong to somebody, and a changed copy may not carry the name.
- **No Bible is called recommended,** in no text and no label. The app never changes a person's Bible for them.
- **A Bible with other verse numbers than the KJV cannot come yet.** Marks, plans, memory verses, groups and related
  passages keep one number for every Bible, and two Bibles stand side by side by it. So such a Bible first needs a way
  to carry a passage from one numbering to the other, in Python and in the app. `tests/test_bibles.py` stops one in
  the catalog, and `find_other_numbers` in `importer.py` the file of a church. Up to 10 chapters may differ, because
  English Bibles end some chapters, such as 3 John, in another place.
- **The app comes with free texts only:** public domain, CC BY or CC BY-SA. The license decides, never taste. A church
  answers itself for its own file.
- **A church's own file is read by the standard,** like those of the catalog, with no rule for a single one. What is
  wrong with it is a `FileError`, in words for the person who attached it.
- **A guest endpoint has `@rate_limit` below `@frappe.whitelist`,** or Frappe 17 does not load the module. Everyone in
  a church can have one address, so choose a limit for all of them together. What helps with a book comes in one
  answer (`get_helps`) with a limit of its own, so it never uses up the chapters of the Bible.
- **A permission row names each right that it does not give, as 0.** Frappe gives a row that leaves out
  `delete`, `share`, `export`, `report`, `print` or `email` these rights, and then the owner can delete over REST.
- **There is no role of our own.** A System Manager looks after the site, a signed-in person keeps their own
  records, and a guest only reads.
- **The tile on the Apps screen is for desk users only.** Frappe sends a website user with exactly one tile
  straight to it, away from the home page that their church chose. Everyone else has the menu item in the
  portal menu. Frappe 17 took that menu out.
- **Say honestly who can see what.** Whoever manages the site can look in the database. So never write "only you
  can see it", in the app or in the manual.
- **Uninstall leaves nothing behind.** A record that has no module, such as the dock, needs a line in
  `setup/uninstall.py`. A default of a user starts with `bit_`.
- **Frappe 17 gives users a random ID.** So `frappe.session.user` and `owner` are keys and no email addresses.
  Read an address from the field `email`.
- **A record file needs a new `modified` time with each change,** or migrate skips it. Use the time that `date`
  gives, never one in the future.
- Start each Python, TypeScript, Vue and CSS file with the two lines that `bibleit/hooks.py` starts with.

## Passages

- `read_passage` takes the exact form and nothing else. Small letters, a space, a verse 0 or `JHN.3.16-16` give None,
  never an error, so one passage has one text and two texts can be compared. The top of `bibleit/passages.py` lists
  each rule. Whoever takes what a person typed turns it into the form first.
- It does not know which chapters a book has. Ask the Bible.
- `bibleit/passages.py` and `frontend/src/data/passages.ts` are twins: the same functions in the same order.
  `bibleit/tests/cases/passages.json` holds both to the same answers. Change all three together.
- The files in `frontend/src/data/` that `node --test` reads import only each other, with `.ts` at the end, because
  Node runs them without a build.
- `OUR_WORDS` holds the words behind `/read/` that are ours. No Bible may have one of them, or the code of a book, as
  its code.

## The app

`cd frontend && yarn install && yarn build` builds it, and `bench build` does the same. Its tests and those of the
page need a build.

- **The build writes `bibleit/www/read.html`, `bibleit/www/read-sw.js` and `bibleit/public/frontend/`.** They are
  not in git. Change `frontend/index.html`, `frontend/read-sw.js` or `bibleit/templates/read/` instead.
- **An address shows the same with the app and without it.** `frontend/src/data/address.ts` gives the answers of
  `bibleit/www/read.py`, and `bibleit/templates/read/scripture.css` styles the words for both.
- **The phone never waits for the server when it has a copy.** The worker answers with the kept page, and
  `data/boot.ts` starts with the kept start data. So the worker's version counts the page and its templates, and
  `get_boot` holds nothing about the person.
- **The words are in IndexedDB (`data/library.ts`), never in the worker's cache,** because another app on the site
  can clear that. `version` of the Bible says whether a kept chapter is still right.
- **A browser can refuse its storage.** Read and write it only through `data/settings.ts`, `data/library.ts` and `data/notes.ts`.
- **An error is said on the screen.** A chapter that did not come has the button **Try again**.
- These files have twins in Python with the same cases: `names.ts`, `search.ts`, `words.ts` and `passages.ts`.
  No expression in them looks behind itself, because older iPhones refuse the whole file for one.
- `frontend/src/drawings/README.md` has the rules for the small drawings.

## More than one Bible

- **`myBible` in `data/settings.ts` is the one owner of a person's Bible,** and `data/mybible.ts` alone decides when it
  changes. Whatever needs a Bible that no address names asks `getOwnBible()` of `data/boot.ts`.
- **What somebody chooses on a device stays there.** `bit_bible`, a default of the user, only tells their other devices
  and the page without JavaScript.
- **A mark lies on a verse and not in a Bible.** So look for it by its passage, and let the Bible only decide between two.
- **A Bible can leave out a verse** that older copies lack. Then `loadWords` gives `""`, and no key while the answer has
  not come. Say "Not in this translation" only for the first.
- **Two Bibles side by side are two chapters, cut into rows by `data/rows.ts`.** No word may be lost, doubled or moved:
  `rows.test.ts` reads every chapter of the KJV and the BSB. `?with=` names the second Bible, and each link inside Read
  has to carry it on: from a sheet `getLinkWay` in `read.ts` does it. `data-work` says whose words a column has.

## What helps to study

The cross-references, the topics, the study notes and the dictionary are works like a Bible: one Bit Work each, a Bit
Part for each chapter, and `can_read` decides about them. The study notes and the dictionary also have a part for each
article, and the topics have only these.

- **The words of notes and articles never change.** Their license would allow it, but their credit on the screen says
  that we changed the form and the links, and no words. `tests/test_studies.py` compares every letter with the files.
- **Only `library/study.py` writes their HTML,** from a short list of tags and with every word escaped. That is why the
  app may show it with `v-html`, and a person's note never.
- **An article has no name like a book.** Its part is `<work>/article.<name>`, and only the introduction of a book has
  the code of the book there, as in `article.JHN`. MariaDB takes small and capital letters for the same, so two names
  have to differ in more than that.
- **A topic is an article with passages in place of HTML.** Its part has the words of its name, `article.self-control`,
  and never a number, so it stays the same when the file gets new topics. It helps with no verse and no book. So it is
  not in `get_studies`, and what counts whether the whole Bible is on the phone does not see it.
- **A name stays out of the topics only for a reason in `library/topics_left_out.json`.** One stays in when a person with
  a real question could be glad to find it, also on a hard subject such as abuse or suicide. No passage is taken away or
  moved, also when it does not fit, because the votes are not ours. `parts/PassageList.vue` shows them, as in **Related**.
- **An address in a credit ends at a space.** `parts/StudyCredit.vue` makes a link of it, so only a period may stand
  right behind it, also in a translation.
- **On a wide page `?with=study` puts them beside the text,** in the place of a second Bible. No work can have the code
  "study" (`OUR_WORDS`). `Read.vue` says which verse they are about, and never while somebody reads an article there.
- **The numbers behind the KJV belong to one Bible.** `source_id` of the work of the kind Words is that of the Bible, and
  `get_original_words` gives the two only together. `strongs.py` counts where a word starts in `words.get_quote`, and
  `getQuote` in `data/words.ts` has to give the same letters. The app cuts nothing when one word is not at its place.
- **The Hebrew and Greek text goes with every Bible,** by the verse numbers of the KJV. Whoever reads the KJV gets the
  Greek words behind it, and everyone else those of NA27: only `getOriginals` in `data/interlinear.ts` decides that.
- **No file of STEPBible may come into this repository,** also not for a test. Its publisher asks for links instead of
  copies. `interlinear.py` names the files with their checksums. A newer version needs new ones, and a look at what the
  notes at the top of the files say has changed.
- **A new study work needs** its file in `library/texts/` and a line in the `README.md` there, an entry in
  `catalog.json` whose credit gives the license and its address, its kind and source in `bit_work.json`, and a reader
  for the kind in `READERS` of `importer.py`. A new kind that helps with a verse also goes into `get_studies` and into
  `Study` in `frontend/src/data/study.ts`, or it gets a field of its own in `get_boot`, and a place in `getWorks` of
  `data/library.ts` and in `parts/Articles.vue`.

## Private records

Notes and highlights (Bit Mark), how far a person is in a plan (Bit Plan Progress), and the verses that they learn
(Bit Memory Verse) belong to one person.

- **A private doctype is a `PrivateDocument`** and has a line in `PRIVATE_DOCTYPES`, in `has_permission`,
  `permission_query_conditions` and `user_data_fields` of `hooks.py`, and one permission row: All, only for the
  owner. `tests/test_privacy.py` fails when one of them is missing. Frappe's code rules refuse the role All, so name
  the file of the doctype in `--exclude` of `.github/workflows/linter.yml` too.
- **Nothing in Frappe may show, copy or send them:** no share, comment, tag, assignment, report, notification or
  webhook. When Frappe gets a new doctype that points to any other, add it to `REFERENCE_FIELDS` and to `doc_events`.
  Frappe counts the records of a heatmap chart with no look at the permissions, so `get_chart` in `private.py` stands
  before its function.
- **No log holds their words.** Frappe writes the form of a failed request to the Error Log, so `PrivateDocument`
  forgets the form before anything can fail.
- **A change of a note is on the phone first (`data/phone.ts`) and on the server later.** It names the version that it changes,
  so no device writes over another. When both changed the same words, both stay.
- **A note is HTML that nobody has cleaned.** The app writes it with Frappe UI's editor (`parts/NoteEditor.vue`), and
  the server keeps each letter, because a cleaned note would look like the note of another device. So show it with
  that editor, which takes only what it knows, or as plain words with `getText` of `data/note.ts`. Never use `v-html`.
  On the server, `sanitize_html(note, always_sanitize=True)` comes before anything else.
- **A tool of the editor needs a button of 44px and must work with no signal.** So a note has no pictures and no files.
- **`data/colors.ts` alone knows which colors lie on a verse.** A mark can have several, and marks can overlap, so the
  page and the foot both ask it. A color goes only from the verses that were tapped, and the rest of the mark keeps it.
- **A record is never deleted by the app.** `removed` marks it, so that the other devices learn of it, and empties the
  words of a note.
- `data/phone.ts` knows no browser and no Vue. `phone.test.ts` plays random stories of lost answers, two windows and
  two people. After a change there, run it with `STORIES=2500`.
- An ended session is not another person: the notes stay and wait. A person who signs out takes their copy along.

## Reading plans

- **A plan has steps, days or weeks, and nobody is ever behind.** The next reading is what is open in the last step
  with a tick, else the step after it. `get_next_reading` in `bibleit/plans/` and `getNextReading` in
  `frontend/src/data/readings.ts` are twins, held to the same answers by `bibleit/tests/cases/plans.json`.
- **Only `api/plans.py` writes Bit Plan and Bit Plan Progress for a person.** A person has no right to change either,
  because a record that a phone sends as a whole would write over the ticks of another phone. `save_progress` takes only
  the ticks that come and go, locks the row (`lock_own` in `private.py`), and can come twice.
- **A tick is a place in the plan, not a passage:** `3.2` is the second passage of step 3. So a plan that somebody
  has started can change a reading or get more, and never lose one.
- **A plan is no private record.** Whoever has its address can read it, also a guest, and a site manager sees who made
  it. No endpoint or page says who did.
- **The files in `bibleit/plans/` are only the first text of each plan.** Every migrate adds the ones that are missing
  and changes none that is there. So a new text in a file reaches a site that has the plan only with a patch, and to hide
  one of ours a manager clears **Offer to Everyone**, because a deleted one comes back.
- **Never change the name of a plan of ours, and never take a reading out of one.** The name is in the progress of every
  reader, and the ticks count the readings.
- **The reminder never asks whether it is the right hour now.** A site that sleeps runs the job late. It asks which
  reminder time was the last one in the person's time zone, and whether it has an email already.
- **An email names no plan and no passage,** because a site manager can read every email that waits to be sent.

## Memory verses

- **`frontend/src/data/review.ts` alone knows when a verse comes back:** the waits, five a day at most, and what "Not
  yet" does. The server only keeps the step and the day, and refuses what the rule cannot give. So a new wait or step
  also changes `LAST_STEP` and `MOST_DAYS` in `bit_memory_verse.py`.
- **There is one record for each person, Bible and passage,** and only `api/memory.py` writes it. The later answer
  counts, by its day. Only `removed` takes a verse away or brings it back, so a late answer never does. Beginning
  with a verse that the person learns already changes nothing, and `instead_of` names the day of an answer that they
  took back.
- `library/memory_verses.json` holds the 52 verses to start with, in the numbers of English Bibles. Don't copy the
  list of a published memory course.
- Plans and memory verses lie in localStorage with `data/kept.ts`, and `data/mine.ts` adds up everything of a person:
  what waits, what a guest has, and what goes at the end of a session. New kinds of records belong there too.

## Groups

- **Nobody reads a Bit Group but through `api/groups.py`,** not even its maker, because every name is in it.
  `has_permission` in `bibleit/groups.py` says no to everyone but Administrator. `write_group` alone decides what a
  person sees: the names, the link and who has finished are for the leaders.
- **A group holds no private records, so its doctypes are not in `PRIVATE_DOCTYPES`:** the account of one leader would
  take the group of the others along. `GROUP_DOCTYPES` has the same rules against sharing, copying and sending.
- **The app says who has finished, and never who has not.** `others` is one number, and it also counts whoever does
  not show their reading.
- **No names and no ticks for children who have no account.** Teachers and parents have to be asked first.
- **A group copies the readings of a plan, each with its day,** so nobody changes them from outside. A new list gets a
  new `progress_key`. What a person has read is a normal Bit Plan Progress with that key as its plan, and the app reads
  with a group as with a plan (`data/plans.ts`).
- **A group goes by the days, or by "We read it together"** once a leader has tapped that. `get_place` in
  `bibleit/groups.py` and `getPlace` in `frontend/src/data/group.ts` are twins, held to the same answers by
  `bibleit/tests/cases/groups.json`. When it goes by the days again, `read_before` keeps what it has read together as
  read, so nobody finds old readings waiting.
- **A change of a group needs a signal,** and `version` keeps two leaders from writing over each other. Only "We read
  it together" waits on the phone.

## Bible files

- **Only `library/usfm.py` reads USFM,** the standard format of Bible files (https://docs.usfm.bible). It does what
  the standard says about a marker and has no rule for one Bible, one language or a fault in a file. A marker that
  it does not know keeps its words, and `Book.unknown` names it.
- **Whatever needs the words of a verse asks `words.get_verses`** for them. It reads them from the HTML of the
  chapter, never from the file a second time.
- **A Bible file is not to be trusted.** `convert` takes its content and never a path. It escapes every word, and no
  regular expression in it may run over the next marker, or a broken file costs minutes.
- **A Bible loads in one step or not at all.** `importer.store` is one transaction, so a load that fails or a worker
  that dies leaves the old text, and a second load gives the same rows. Add no commit in the middle.
- **A new rule for a marker needs a test** that fails without it. `tests/test_bibles.py` compares every word and every
  letter of each Bible in the catalog with its file. A new Bible needs a line in its `FOUND`.
- **The search has one rule on the server and on the phone.** The phone searches a Bible that it holds as a whole, and
  asks `api/library.py` for every other. The cases are in `bibleit/tests/cases/search.json`.

## Recordings

- **`library/catalog.json` names who reads a Bible aloud, the same on every site.** The sound stays on the publisher's
  server. `frontend/src/data/recordings.ts` makes the address of a chapter.
- **A recording has to read the words of our file,** and no test hears when it does not. eBible's file of the BSB has the
  older words of about 870 verses that its publisher has changed (https://bereanbible.com/changelog.txt). Bob Souer and
  Jordan Scott Gilbert read these too. Barry Hays, David, Sophia, Arabella and Frederick Surrey read the new ones, so
  they are not in the catalog. After a new file of the BSB, compare Leviticus 3 and 2 Corinthians 8 again.
- **A file can hold another chapter than its name says.** `left_out` names these. Before a recording comes in, compare
  the length of each of its files with the other readers.
- **What is perhaps a computer voice comes after the persons, and its credit says "perhaps".** The publisher does not say
  what David and Sophia are, so nothing here may say it as a fact. Bible Hub names Joel David as the narrator of the
  KJV, but the files of both have the same spoken title and the same track numbers, as from one tool.
- **`frontend/src/data/player.ts` is the one owner of what plays,** with one sound for the whole app. `player.state` comes
  from the events of that sound, never from a tap, because the controls of a phone and other apps stop it too.
- **At the end of a chapter `play()` comes with nothing awaited before it.** A phone with a locked screen lets the next
  chapter start only then, and no check on a computer shows when this breaks.
- **Nothing asks the publisher's server before the person taps Play,** and the first time the sheet says who sees it.
  `<meta name="referrer">` in `templates/read/head.html` keeps the address of the site from that server.
- **A slider that has the focus keeps its words while the voice reads,** or a screen reader talks over the voice.

## Words

- Every text that a person sees goes through `_()` in Python and Jinja, and `__()` in JavaScript.
- Write plain English with short sentences and US spelling, as you would explain it to a colleague. Never use an
  em dash or an en dash. Only the text of a Bible keeps its own.
- The app has six words to learn: Bible, highlight, note, plan, memory verse and group. Don't add a second word
  for one of them. A note is what a person writes. Those that come with the site are "study notes", unless **Study**
  or the name of their work stands above them.
- Write "person" or "individual".
- `bibleit/locale/` has the app in other languages. After you change a text, run
  `bench generate-pot-file --app bibleit` and `bench update-po-files --app bibleit`, then write the Spanish in
  `es.po`. `tests/test_translations.py` fails when a Spanish text is missing. Say "tú", and keep to the words that are
  there already.
- A language is offered in the app as soon as `bibleit/locale/` has its file. The choice is Frappe's own: the field
  `language` of the User, and the cookie `preferred_language` for a guest.
- In the frontend, don't put a template string inside another one in a file with `__()`. Frappe then misses every
  later text of that file.

## The manual

Whoever changes what a person sees also changes its page in `manual/`, in the same commit. The manual tells
only what is there today.

- Each folder is one part. Each file in it is a page with `title`, `emoji` and `sidebar_position` between two
  `---` lines. The file name becomes the address, so keep it when the title changes.
- `manual/.wiki.json` is the sidebar. The `slug` of a folder is the folder's name.
- The wiki never shows the `README.md` of a folder: the address of the folder opens its first page. So put every
  fact on a page.
- Write for a church volunteer. Say what to open, what to tap and what happens, with the words on the screen in
  bold, and number the steps. Words such as desk, doctype and bench mean nothing to them.
- Keep a paragraph on one line and under about 80 words, because the wiki makes a line break of every line end.
- A link to another page is relative, such as `[Install](site/install.md)`. An address of the app, such as
  `/read`, stands in backticks, because the wiki is another website.
- Use few callouts, each with a title and closed with `:::`: `:::note[Example]`, `:::tip`, `:::caution` and, for
  what is lost for good, `:::danger`.
- `docs/screenshots.py` takes the pictures, each in a light and a dark one. Its first lines say how. When you change a
  screen that a page shows, take its picture again, on a site that has only the sample data.

## Checks

Run them before a commit. GitHub runs the same ones (`.github/workflows/`). Tests use made-up names and
`example.com` addresses.

| Check | Command |
| --- | --- |
| Style, with the versions that `.pre-commit-config.yaml` pins | `uvx pre-commit run --all-files` |
| Tests | `bench --site <test site> run-tests --app bibleit` |
| Tests of the frontend | `cd frontend && node --test && yarn typecheck` |
| Uninstall leaves nothing behind | in the folder `sites` of the bench: `../env/bin/python ../apps/bibleit/scripts/check_uninstall.py <test site without Bibleit>` |
| Frappe's code rules | `uvx semgrep scan --metrics=off --error --config <clone of frappe/semgrep-rules>/rules --config r/python.lang.correctness --exclude bit_mark.json --exclude bit_plan_progress.json --exclude bit_memory_verse.json .` |
| Known faults in the packages | `uvx pip-audit .` |
| IBTools standards | `python3 <clone of IBToolsDev/.github>/scripts/check_standards.py --repo IBToolsDev/bibleit .` |
