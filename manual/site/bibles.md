---
title: Add a Bible
emoji: 📚
sidebar_position: 2
---
A new website has no Bible yet. The King James Version, in the text of 1769, comes with Bibleit, so you can add it without the internet. The same is true of the cross-references, the lists of related passages for each verse. More Bibles will follow.

<picture>
  <source srcset="../../bibleit/public/manual/site/bibles-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../../bibleit/public/manual/site/bibles-light.webp" alt="The list of Bibles, with the button Add Bible at the top right">
</picture>

1. Sign in with the account that manages the website, and open **Bibles** on the left.
2. Tap **Add Bible** at the top right. The window **Add Bibles** opens, and the King James Version and the cross-references have a tick.
3. Tap **Get**.
4. Wait until the list says **Ready**. That takes less than a minute. When nothing changes, load the page again.

Now everyone can read it at `/read`, and find [related passages](../reading/related.md). See [Open a Passage](../reading/passages.md).

## What the list says

| Word | What it means |
| --- | --- |
| **Waiting** | The website will load the text soon. |
| **Getting** | The website is loading the text now. |
| **Ready** | People can read it. |
| **Failed** | Something went wrong. Open the Bible to see why. |

When a Bible stays on **Waiting** or **Getting** for more than a few minutes, or says **Failed**, open it and tap **Try again**. You can do that as often as you like. A Bible that people could read before stays as it was until the new text is there. When it always stays on **Waiting**, the background jobs of your website are not running. Ask the person who looks after the server.

## Which Bible opens first

With one Bible, that one opens. With more than one, a new reader chooses. To choose for them, open **Settings** and set **Bible for New Readers**.

## Take a Bible away

Open the Bible, tap the three dots at the top right, then **Delete**. Links to it then no longer open it. You can add it again at any time, and the same links work again.

:::note[Printing the King James Version in the United Kingdom]
The King James Version is in the public domain. In the United Kingdom, the Crown holds the right to print it. Reading it on your website is fine, but whoever prints copies there needs permission.
:::
