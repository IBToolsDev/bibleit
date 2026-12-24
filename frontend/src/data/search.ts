// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The twin of `bibleit/library/search.py`, which has the reasons for each step. `bibleit/tests/cases/search.json`
// tests both. No expression looks behind itself, because older iPhones refuse the whole file for one.

import { getVerses } from "./words.ts";

const ACCENTS = /[\u0300-\u036f]/g;
const APOSTROPHES = /[\u2018\u2019\u02bc]/g;
const NOT_IN_WORDS = /[^\p{L}\p{N}']+/gu;
const WORD = /[\p{L}\p{N}\p{M}'\u2018\u2019\u02bc]+/gu;

const MOST_WORDS = 8;
const PAGE = 50;

/** What `library.search` answers, and `searchChapters` for a Bible on this phone. */
export interface Found {
	/** Whether the verses hold the words as they stand, or all of them in any order. */
	together: boolean;
	counts: { together: number; all: number };
	/** The code of each book with its number of verses. */
	books: [string, number][];
	/** The next verses: the passage and its words. */
	verses: [string, string][];
}

/** Small letters without accents and punctuation, with one space between words. */
export function fold(text: string): string {
	return text
		.toLowerCase()
		.normalize("NFD")
		.replace(ACCENTS, "")
		.normalize("NFC")
		.replace(APOSTROPHES, "'")
		.replace(NOT_IN_WORDS, " ")
		.trim();
}

/** One line for each verse: number, tab, folded words. */
export function getSearchText(chapterHtml: string): string {
	return Array.from(getVerses(chapterHtml), ([verse, words]) => `${verse}\t${fold(words)}`).join("\n");
}

/** The numbers of the verses that hold these folded words as whole words, in one pass over the chapter. */
function searchChapter(searchText: string, words: string): string[] {
	if (!searchText.includes(words)) return [];

	// Folded words hold no sign with a meaning in an expression.
	const expression = new RegExp(`[\\t ']${words}(?![^\\n '])`, "g");
	const verses: string[] = [];
	let hit = expression.exec(searchText);
	while (hit) {
		const lineStart = searchText.lastIndexOf("\n", hit.index) + 1;
		verses.push(searchText.slice(lineStart, searchText.indexOf("\t", lineStart)));

		const lineEnd = searchText.indexOf("\n", expression.lastIndex);
		if (lineEnd < 0) break;
		expression.lastIndex = lineEnd;
		hit = expression.exec(searchText);
	}
	return verses;
}

/** Chapter and verse of each hit. *chapters* holds the name and the search text of each chapter. */
export function search(chapters: Iterable<[string, string]>, question: string, together: boolean): [string, string][] {
	const folded = fold(question);
	if (!folded) return [];
	const parts = together ? [folded] : folded.split(" ").slice(0, MOST_WORDS);

	const hits: [string, string][] = [];
	for (const [name, searchText] of chapters) {
		const [first, ...others] = parts.map((words) => searchChapter(searchText, words));
		for (const verse of first) if (others.every((verses) => verses.includes(verse))) hits.push([name, verse]);
	}
	return hits;
}

/** The twin of `search_bible`. *getHtml* gives the HTML of a chapter. */
export function searchBible(
	chapters: [string, string][],
	getHtml: (chapter: string) => string,
	question: string,
	{ together, book = "", offset = 0 }: { together?: boolean; book?: string; offset?: number },
): Found {
	const hits = { together: search(chapters, question, true), all: search(chapters, question, false) };
	const isTogether = together ?? hits.together.length > 0;
	const chosen = isTogether ? hits.together : hits.all;

	const books = new Map<string, number>();
	for (const [chapter] of chosen) {
		const code = chapter.split(".")[0];
		books.set(code, (books.get(code) ?? 0) + 1);
	}
	const shown = chosen.filter(([chapter]) => !book || chapter.startsWith(`${book}.`)).slice(offset, offset + PAGE);
	return {
		together: isTogether,
		counts: { together: hits.together.length, all: hits.all.length },
		books: [...books],
		verses: shown.map(([chapter, verse]) => [`${chapter}.${verse}`, getVerses(getHtml(chapter)).get(verse)!]),
	};
}

/** The words of a verse in pieces, so that the found ones can be marked. */
export function getPieces(words: string, question: string, together: boolean): { text: string; isHit: boolean }[] {
	const wanted = fold(question).split(" ");
	const all = Array.from(words.matchAll(WORD), (match) => ({ start: match.index, end: match.index + match[0].length, folded: fold(match[0]) }));
	const isSame = (word: string | undefined, one: string) => word === one || Boolean(word?.startsWith(`${one}'`));
	const spans = together
		? all.flatMap((word, place) => {
				const isHit = wanted.every((one, step) => isSame(all[place + step]?.folded, one));
				return isHit ? [{ start: word.start, end: all[place + wanted.length - 1].end }] : [];
			})
		: all.filter((word) => wanted.slice(0, MOST_WORDS).some((one) => isSame(word.folded, one)));

	const pieces: { text: string; isHit: boolean }[] = [];
	let place = 0;
	for (const { start, end } of spans) {
		if (start < place) continue;
		pieces.push({ text: words.slice(place, start), isHit: false }, { text: words.slice(start, end), isHit: true });
		place = end;
	}
	return [...pieces, { text: words.slice(place), isHit: false }].filter((piece) => piece.text);
}
