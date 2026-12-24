// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The twin of `bibleit/library/words.py`: reads the words of each verse from the HTML of a chapter, only from our own.

const TAG = /(<[^>]*>)/;
const VERSE = /data-v="([^"]+)"/;
const ESCAPED: Record<string, string> = { "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&#x27;": "'" };

/** Verse number ("3", or "29-30" for a joined verse) to its words, without the number and the notes. */
export function getVerses(chapterHtml: string): Map<string, string> {
	const verses = new Map<string, string>();
	const openTags: string[] = [];
	let verse = "";

	for (const piece of chapterHtml.split("<aside>")[0].split(TAG)) {
		if (piece.startsWith("</")) {
			if (openTags.pop() === "verse") verse = "";
		} else if (piece.startsWith("<")) {
			const start = VERSE.exec(piece);
			openTags.push(start ? "verse" : piece);
			// A verse can go on in the next paragraph: its words must not join.
			if (start) {
				verse = start[1];
				verses.set(verse, `${verses.get(verse) ?? ""} `);
			}
		} else if (verse && openTags.at(-1) !== "<sup>") {
			verses.set(verse, verses.get(verse) + piece.replace(/&(?:amp|lt|gt|quot|#x27);/g, (sign) => ESCAPED[sign]));
		}
	}

	for (const [number, words] of verses) verses.set(number, words.replace(/\s+/g, " ").trim());
	return verses;
}

/** Words to show or share outside their chapter. The sign of a new paragraph belongs to the printed page. */
export function getQuote(words: string): string {
	return words.replace(/\u00b6\s*/g, "");
}
