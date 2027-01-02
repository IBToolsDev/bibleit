// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The Hebrew and Greek words behind the words of the KJV, as `bibleit/library/strongs.py` writes them.

import { BOOKS, readPassage } from "./passages.ts";
import { type Credited, isTouching } from "./study.ts";

/** These words of the site, as `library.get_original_words` gives them. */
export interface OriginalWords extends Credited {
	/** The code of the Bible that they stand behind. */
	bible: string;
}

/** A word of a verse: where it starts in its quote, the word, and in a chapter its number, such as "G25". */
export type Place = [start: number, word: string, number?: string];

/** What the dictionaries say about a number. `meanings`, `usage` and `origin` are HTML, and each can be empty. */
export interface Entry {
	word: string;
	lang: string;
	transliteration: string;
	pronunciation: string;
	meanings: string[];
	/** How the KJV translates it. */
	usage: string;
	origin: string;
	/** Each verse with the word, and the words of the KJV for it. */
	verses: [passage: string, ...places: Place[]][];
}

/** A piece of a verse. Only the words behind which something stands have a place. */
export interface Piece {
	text: string;
	place?: Place;
}

/** A verse with its number, its words and their pieces. */
export interface TaggedVerse {
	number: string;
	words: string;
	pieces: Piece[];
}

/** The words of a verse, cut at these places. When the Bible has a newer text, the places can lie on other words. Then
 * nothing is cut. */
export function cutWords(words: string, places: Place[]): Piece[] {
	if (places.some(([start, word]) => !words.startsWith(word, start))) return [{ text: words }];

	const pieces: Piece[] = [];
	let end = 0;
	for (const place of places) {
		const [start, word] = place;
		pieces.push({ text: words.slice(end, start) }, { text: word, place });
		end = start + word.length;
	}
	return [...pieces, { text: words.slice(end) }].filter((piece) => piece.text);
}

const ARAMAIC = ["EZR.4.8-6.18", "EZR.7.12-26", "JER.10.11", "DAN.2.4-7.28"].map((passage) => readPassage(passage)!);

/** In which language these verses were written. The Aramaic parts have a few Hebrew words too. */
export function getLanguage(passage: string): "Greek" | "Hebrew" | "Hebrew or Aramaic" {
	const asked = readPassage(passage)!;
	if (BOOKS.indexOf(asked.book) >= BOOKS.indexOf("MAT")) return "Greek";
	return ARAMAIC.some((part) => part.book === asked.book && isTouching(part, asked)) ? "Hebrew or Aramaic" : "Hebrew";
}
