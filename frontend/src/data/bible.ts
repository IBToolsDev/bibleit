// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import names from "../../../bibleit/library/names.json" with { type: "json" };
import { type Passage, readPassage } from "./passages.ts";

/** A book of a Bible, as `importer.describe_book` writes it. */
export interface Book {
	code: string;
	name: string;
	short_name: string;
	chapter_label: string;
	/** The last verse of each chapter. */
	last_verses: Record<string, number>;
}

/** A Bible or what helps with it: what the phone keeps chapter by chapter. */
export interface Work {
	/** Its code, which is a part of every address. */
	name: string;
	/** Grows with each load of the text. */
	version: number;
}

/** Somebody who reads a Bible aloud, as `library/catalog.json` names them. */
export interface Recording {
	reader: string;
	/** Where the sound comes from. It starts with "Perhaps a computer voice" where the publisher does not say. */
	credit: string;
	/** With the places {number}, {book} and {chapter}, which `getSoundAddress` fills in. */
	address: string;
	/** Chapters such as "LUK.14", whose file holds another chapter. */
	left_out?: string[];
}

/** A Bible of the site, as `library.get_bibles` gives it. */
export interface Bible extends Work {
	title: string;
	short_title: string;
	language: string;
	direction: "ltr" | "rtl";
	license: string;
	credit: string;
	source: string;
	/** A kept copy from before a church could bring its own Bible has no such field. */
	who_can_read?: "Everyone" | "Signed-in people";
	books: Book[];
	/** A person before what is perhaps a computer voice. A kept copy from before the recordings has no such field. */
	recordings?: Recording[];
}

/** The usual short names of the books, and what one psalm is called, by language. */
export const NAMES: Record<string, { one_psalm: string; names: Record<string, string[]> } | undefined> = names;

/** Whether a guest gets nothing of this Bible. */
export const needsAccount = (bible: Bible): boolean => bible.who_can_read === "Signed-in people";

export function getBook(bible: Bible, code: string): Book | undefined {
	return bible.books.find((book) => book.code === code);
}

/** Such as "John 3" or "Psalm 23", for "JHN.3". */
export function getChapterTitle(bible: Bible, chapter: string): string {
	const [code, number] = chapter.split(".");
	const book = getBook(bible, code)!;
	const isPsalm = code === "PSA";
	const name = isPsalm ? book.chapter_label || NAMES[bible.language]?.one_psalm || book.name : book.name;
	return `${name} ${number}`;
}

/** Such as "John 3:16-18" or "John 2:19-3:2". */
export function getReference(bible: Bible, { book, chapter, verse, lastChapter, lastVerse }: Passage): string {
	const title = getChapterTitle(bible, `${book}.${chapter}`);
	if (lastChapter !== chapter) return verse ? `${title}:${verse}-${lastChapter}:${lastVerse}` : `${title}-${lastChapter}`;
	return verse ? `${title}:${verse}${lastVerse === verse ? "" : `-${lastVerse}`}` : title;
}

/** Whether the Bible has the place where the passage starts. */
export function hasStart(bible: Bible, { book, chapter, verse }: Passage): boolean {
	return (getBook(bible, book)?.last_verses[chapter] ?? -1) >= (verse ?? 0);
}

/** Whether the Bible has the first and the last verse of the passage. */
export function hasPassage(bible: Bible, passage: Passage): boolean {
	const { lastChapter, lastVerse } = passage;
	return hasStart(bible, passage) && hasStart(bible, { ...passage, chapter: lastChapter, verse: lastVerse });
}

/** The chapter before (-1) or after (1) this one, also in the next book. */
export function getNeighbor(bible: Bible, chapter: string, step: -1 | 1): string | undefined {
	const chapters = bible.books.flatMap((book) => Object.keys(book.last_verses).map((number) => `${book.code}.${number}`));
	const place = chapters.indexOf(chapter);
	return place < 0 ? undefined : chapters[place + step];
}

/** John 1, or the first chapter of a Bible without John. */
export function getFirstChapter(bible: Bible): string {
	const book = getBook(bible, "JHN") ?? bible.books[0];
	return `${book.code}.${Object.keys(book.last_verses)[0]}`;
}

/** The chapter where a passage starts: "JHN.3" for "JHN.3.16-18". */
export function getChapter(passage: string): string {
	const { book, chapter } = readPassage(passage)!;
	return `${book}.${chapter}`;
}
