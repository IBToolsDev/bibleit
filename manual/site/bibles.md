---
title: Add a Bible
emoji: 📚
sidebar_position: 2
---
A new website has no Bible yet. Two come with Bibleit: the King James Version (KJV) in the text of 1769, and the Berean Standard Bible (BSB) in the English of today. So do the cross-references, the lists of related passages for each verse, [topics](#add-topics), [study notes and a Bible dictionary](#add-study-notes-and-a-dictionary), and [the Hebrew and Greek words](#add-the-hebrew-and-greek-words). Only the Hebrew and the Greek text need the internet when you add them.

<picture>
  <source srcset="../../bibleit/public/manual/site/bibles-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../../bibleit/public/manual/site/bibles-light.webp" alt="The list of Bibles, with the button Add Bible at the top right">
</picture>

1. Sign in with the account that manages the website, and open **Bibles** on the left.
2. Tap **Add Bible** at the top right. The window **Add Bibles** opens. On a new website, the King James Version and the cross-references have a tick.
3. Tick each Bible that you want. **On this site** stands beside the ones that you have already.
4. Tap **Get**.
5. Wait until the list says **Ready**. That takes less than a minute. When nothing changes, load the page again.

Now everyone can read it at `/read`, and find [related passages](../reading/related.md). See [Open a Passage](../reading/passages.md). People can also [listen to both Bibles](../reading/listen.md). The sound comes from openbible.com and takes no room on your website.

## Add a second Bible

You can add another Bible at any time, in the same way. Whoever reads on your website already stays in their Bible and in their place. From then on, everyone can [choose their Bible and compare a verse](../reading/bibles.md) in both.

## Use your own Bible file

Your church may read another translation, or one that your own people made. You can add it when you have two things:

- **The right to show it.** Most newer translations belong to a publisher, so ask the publisher first. Bibleit does not check this for you.
- **The text in USFM,** the format that Bible translators use everywhere. The publisher, or a program such as Paratext, gives you one file for each book. The names of the files end with `.usfm` or `.sfm`. Put all of them into one zip.

1. Open **Bibles**, tap **Add Bible** and then **Use your own file**.
2. Fill in the names and the language. The **Short Title** is what people see at the top of the page. It also becomes a part of every link: `NKJV` gives `/read/nkjv`. You can change the title later, but the link stays as it is.
3. Under **File**, tap **Attach** and choose the zip.
4. Under **Who Can Read It**, choose one of the two answers below.
5. Under **Credit**, type the copyright line that the publisher asks for. It stands at every verse that somebody shares.
6. Tap **Save** and wait until the list says **Ready**. Then open the Bible: **What Was Loaded** says how many books, chapters and verses are there.

| Who can read it | What that means |
| --- | --- |
| **Signed-in people** | Everyone with an account on your website. Nobody else sees the text or its name, and it goes from the phone when somebody signs out. If people make their own account on your website, everyone can get one. |
| **Everyone** | Everyone who opens your website, as with the other Bibles. |

If the list says **Failed**, open the Bible. **Why It Failed** says what is wrong with the file. Under **File**, tap **Clear** and then **Yes**. A message says that the file is missing: close it. Then attach a better file, and Bibleit loads it at once. You bring a newer text in the same way, and people keep the old one until the new one is ready.

Bibleit reads only Bibles that count their verses like the King James Version. Most English ones do. Many in other languages count the title of a psalm as a verse, and those cannot come yet.

:::danger[Not for a secret project]
Do not add a translation whose language or team must stay unknown. Everyone with an account sees its name and its words, and whoever manages the website can open the file.
:::

## Add topics

Topics help whoever knows no passage to begin with: under `anger` they [find passages about it](../reading/search.md#find-a-topic). They are in English and have no tick, so your church chooses. Tap **Add Bible**, tick **Topics of openbible.info** and tap **Get**. They need about 1 MB on your website.

Visitors of openbible.info made this list. They look for a topic there and vote on its passages, so now and then a passage does not fit. There are hard topics too, such as abuse, divorce and suicide. Bibleit leaves out 70 names, such as insults and the names of companies, and changes no passage. To look at the topics first, open `www.openbible.info/topics` and look for one.

You can delete them like a Bible. The topics then leave each phone at its next visit with a signal.

## Add study notes and a dictionary

Two works in English help people to [study a verse](../reading/study.md). Neither has a tick, so your church chooses. Tap **Add Bible**, tick the ones that you want and tap **Get**.

| In the list | Whose words they are | Room on your website |
| --- | --- | --- |
| **Tyndale Open Study Notes** | Tyndale House Publishers | about 9 MB |
| **Aquifer Open Bible Dictionary** | Mission Mutual, from the Tyndale Open Bible Dictionary of Tyndale House Publishers | about 14 MB |

For comparison, a Bible takes about 11 MB. Both works have the license CC BY-SA 4.0: whoever passes on a changed copy of the words does so under the same license.

You can read the dictionary before you add it. Open `catalog.aquifer.bible`, search for `Bible Dictionary` and tap **Aquifer Open Bible Dictionary**. You can read it there or get it as a PDF.

The publisher of the study notes has no page to read them. To look at them first, add them, tap some verses that you know well and then **Study**. If they do not suit your church, delete them again. Until then, everyone who reads on your website can open them too.

The study notes were written beside the New Living Translation. So the words that a note quotes can differ from the KJV or the BSB that a person reads.

You can delete each one like a Bible. When both are gone, and the Hebrew and Greek words too, the button **Study** leaves each phone at its next visit with a signal.

## Add the Hebrew and Greek words

Three more works let people [see the Hebrew and Greek words](../reading/words.md) behind a verse. None has a tick, and they are best together. Tap **Add Bible**, tick them and tap **Get**.

| In the list | What people get | Room on your website |
| --- | --- | --- |
| **Hebrew and Greek Words of the KJV** | They tap a word of the KJV and see the dictionary entry behind it. The Hebrew and Greek texts use the same dictionary. | about 21 MB |
| **The Hebrew Old Testament, Word by Word** | Each Hebrew word of a verse, how to say it, what it means there and its form. | about 18 MB |
| **The Greek New Testament, Word by Word** | The same for the Greek words. | about 10 MB |

- **The first one needs the King James Version** on your website. When you delete the KJV, nobody sees this work until the KJV is there again. The other two work with every Bible.
- **The two texts come from the internet.** STEPBible.org asks everyone to get its files from its own place and to pass on no copies. So your website gets them from `raw.githubusercontent.com`: about 71 MB for the Hebrew and 31 MB for the Greek. That can take a few minutes. When the list says **Failed**, look whether your website has internet, and tap **Try again**.
- **You may use all of them freely.** The two texts and the Hebrew dictionary have the license CC BY 4.0, which asks for the names of the people who made them. Bibleit shows these. The rest is in the public domain.

## What the list says

| Word | What it means |
| --- | --- |
| **Waiting** | The website will load the text soon. |
| **Getting** | The website is loading the text now. |
| **Ready** | People can read it. |
| **Failed** | Something went wrong. Open the Bible to see why. |

When a Bible stays on **Waiting** or **Getting** for more than a few minutes, or says **Failed**, open it and tap **Try again**. You can do that as often as you like. A Bible that people could read before stays as it was until the new text is there. When it always stays on **Waiting**, the background jobs of your website are not running. Ask the person who looks after the server.

## Which Bible opens first

With one Bible, that one opens. With more than one, the app asks a new reader **Which Bible do you read?** To let one Bible open without this question, open **Settings** and set **Bible for New Readers**. Everyone can still change to another one.

## Take a Bible away

Open the Bible, tap the three dots at the top right, then **Delete**. Whoever read it is asked to choose another one, and their notes and highlights stay. A link to it then offers the same passage in another Bible. You can add it again at any time, and the same links work again.

:::note[Printing the King James Version in the United Kingdom]
Both Bibles are in the public domain. In the United Kingdom, the Crown holds the right to print the King James Version. Reading it on your website is fine, but whoever prints copies there needs permission.
:::
