// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// Two Bibles side by side: a chapter of each, cut so that verse stands beside verse. It reads only our own HTML, as
// `dress.ts` does, and each word, footnote and heading keeps its tags and its place in the order.

import { getSpan } from "./dress.ts";

const BLOCK = /<(p|h\d) class="(\w+)">(.*?)<\/\1>/gs;
const VERSE = /^<span data-v="([^"]+)">/;

/** What one Bible has in a row, as HTML. */
export interface Cell {
	/** The headings before the verse. */
	headings: string;
	/** The verse with its paragraphs and lines, or "" when the Bible leaves it out. */
	words: string;
}

export interface Row {
	/** The first verse in it. Headings after the last verse have a row with Infinity. */
	verse: number;
	cells: [Cell, Cell];
}

/** The rows of a chapter in two Bibles. A joined verse, such as 29-30, stands beside each of its verses. */
export function getRows(first: string, second: string): Row[] {
	const pieces = [cutVerses(first), cutVerses(second)].flatMap((verses, side) => verses.map((verse) => ({ ...verse, side })));
	const rows: Row[] = [];
	let last = 0;
	for (const { side, from, to, headings, words } of pieces.sort((a, b) => a.from - b.from || a.side - b.side)) {
		if (from > last) rows.push({ verse: from, cells: [{ headings: "", words: "" }, { headings: "", words: "" }] });
		last = Math.max(last, to);
		const cell = rows.at(-1)!.cells[side];
		if (cell.words) cell.words += headings + words;
		else Object.assign(cell, { headings, words });
	}
	return rows;
}

interface Verse extends Cell {
	from: number;
	to: number;
}

/** A verse can lie in several paragraphs or lines. Each part of it gets a copy of the paragraph around it. */
function cutVerses(chapter: string): Verse[] {
	const verses: Verse[] = [];
	let label = "";
	// What stands before a verse belongs to it, or into it when the verse has begun already.
	let before = "";
	for (const [, tag, kind, content] of chapter.matchAll(BLOCK)) {
		if (!content) continue;
		for (const part of content.split(/(?=<span data-v=")/)) {
			const block = `<${tag} class="${kind}">${part}</${tag}>`;
			const found = VERSE.exec(part)?.[1];
			if (!found) {
				before += block;
				continue;
			}
			if (found === label) verses.at(-1)!.words += before + block;
			else {
				const [from, to] = getSpan(found);
				verses.push({ from, to, headings: before, words: block });
			}
			label = found;
			before = "";
		}
	}
	if (before) verses.push({ from: Infinity, to: Infinity, headings: before, words: "" });
	return verses;
}
