// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The twin of `bibleit/library/names.py`. `bibleit/tests/cases/names.json` tests both.

import { type Bible, NAMES } from "./bible.ts";
import { type Passage, readPassage, writePassage } from "./passages.ts";
import { fold } from "./search.ts";

const TYPED =
	/^(?<name>.*?\p{L})[\s.]*(?:(?<chapter>\d+)(?:[\s:.,]+(?<verse>\d+))?(?:\s*[-\u2013]\s*(?:(?<lastChapter>\d+)\s*[:.,]\s*)?(?<last>\d+))?)?$/u;
// Longer than each name of a book.
const MOST_SIGNS = 80;

/** What a person can mean: the passage in each book whose name fits, or the codes of the books when they name no chapter. */
export function findPassages(typed: string, bible: Bible): string[] {
	const parts = typed.length <= MOST_SIGNS ? TYPED.exec(typed.trim())?.groups : undefined;
	if (!parts) return [];

	const books = findBooks(parts.name, bible);
	if (!parts.chapter) return books;

	const [chapter, verse, lastChapter, last] = [parts.chapter, parts.verse, parts.lastChapter, parts.last].map((number) =>
		number === undefined ? null : Number(number),
	);
	const passages = books.map((book): Passage => {
		if (verse === null) return { book, chapter: chapter!, verse, lastChapter: last ?? chapter!, lastVerse: null };
		return { book, chapter: chapter!, verse, lastChapter: lastChapter ?? chapter!, lastVerse: last ?? verse };
	});
	return passages.map(writePassage).filter(readPassage);
}

/** The one passage that a person means, or the code of a book. Undefined when none or more than one fits. */
export function findPassage(typed: string, bible: Bible): string | undefined {
	const found = findPassages(typed, bible);
	return found.length === 1 ? found[0] : undefined;
}

/** The names of the books of a Bible, ready to compare. Making them takes a moment, and a long plan asks for each line. */
let known = new WeakMap<Bible, { code: string; names: string[] }[]>();
let personLanguage = "en";

/** A person can also type the names of their own language: "Juan 3:16" opens John 3:16 in the KJV. */
export function setNamesLanguage(language: string): void {
	personLanguage = language.split("-")[0];
	known = new WeakMap();
}

function getNames(bible: Bible): { code: string; names: string[] }[] {
	const usual = [...new Set([bible.language, personLanguage])].map((language) => NAMES[language]?.names ?? {});
	const make = () => bible.books.map(({ code, name, short_name }) => ({ code, names: [code, name, short_name, ...usual.flatMap((names) => names[code] ?? [])].map(squeeze) }));
	if (!known.has(bible)) known.set(bible, make());
	return known.get(bible)!;
}

/** The codes of the books with exactly this name, else of all whose name starts like this. */
export function findBooks(name: string, bible: Bible): string[] {
	const typed = squeeze(name);
	if (!typed) return [];

	const books = getNames(bible);
	const exact = books.filter((book) => book.names.includes(typed));
	const found = exact.length ? exact : books.filter((book) => book.names.some((one) => one.startsWith(typed)));
	return found.map((book) => book.code);
}

/** Without spaces, accents and capitals, so that "1 Cor." and "1cor" are the same. */
function squeeze(name: string): string {
	return fold(name).replaceAll(" ", "");
}
