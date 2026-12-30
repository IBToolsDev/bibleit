// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { __ } from "./translate.ts";

// All of this reads only the HTML that `bibleit/library/usfm.py` makes, where every word of a Bible is escaped.
const PAGE_MARK = / class="is-passage"(?: id="passage")?/g;
const NOTE_LINK = /<a class="n" href="#n(\d+)"><sup>([a-z]+)<\/sup><\/a>/g;
// The word before the footnotes, or only a space between the two: with no break there, they stay together as well.
const WORD_WITH_NOTES = /(?:[^\s<>]+|\s)(?:<button type="button" class="foot-mark".*?<\/button>)+/g;
const NUMBER = /<sup>([\d-]+)<\/sup>(<span class="wj">)?\s*(<span class="together">.*?<\/span>|[^\s<]*)/g;
const NOTE = /<p id="n\d+">(.*?)<\/p>/gs;

/** The HTML of a chapter as the server stores it, from a page where it marked a passage. */
export function undress(html: string): string {
	return html.replace(PAGE_MARK, "").replaceAll("&nbsp;", "\u00a0");
}

/** The words of a chapter with real buttons for the verse numbers and the footnotes, which stand apart. */
export function dress(html: string): { words: string; notes: string[] } {
	const [words, notes = ""] = html.split("<aside>");
	return {
		words: words
			.replace(
				NOTE_LINK,
				(_match, number, letter) =>
					`<button type="button" class="foot-mark" data-note="${number}" aria-label="${__("Footnote {0}", [letter])}">${letter}</button>`,
			)
			// A footnote stays on one line with the word before it, and a number with the word behind it.
			.replace(WORD_WITH_NOTES, '<span class="together">$&</span>')
			.replace(
				NUMBER,
				(_match, verse, red = "", word) =>
					`${red}<span class="together"><button type="button" class="number" aria-label="${__("Verse {0}", [verse])}">${verse}</button>${word}</span>`,
			),
		notes: Array.from(notes.matchAll(NOTE), (note) => note[1]),
	};
}

/** The first and the last verse of a label: "3", or "29-30" for a joined verse. */
export function getSpan(label: string): [number, number] {
	const [first, last = first] = label.split("-").map(Number);
	return [first, last];
}
