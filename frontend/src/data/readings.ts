// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type Bible, getBook, getReference, hasPassage } from "./bible.ts";
import { findBooks, findPassage, findPassages } from "./names.ts";
import { readPassage } from "./passages.ts";

// The readings of a plan. A plan has steps, one for each day or week, and a step has one or more passages. A tick such as
// "3.2" stands for step 3, passage 2.

/** A plan as `plans.get_plan` gives it. */
export interface Plan {
	name: string;
	title: string;
	about: string;
	pace: "Day" | "Week";
	/** One text for each step, such as "GEN.1 MAT.1". */
	readings: string[];
	removed: boolean;
	modified: string;
}

/** A step, and what is still to read in it. */
export interface Reading {
	step: number;
	open: string[];
}

export const getPassages = (readings: string[], step: number): string[] => readings[step - 1]?.split(" ") ?? [];

/** The passages of a step that have no tick. */
export function getOpen(readings: string[], step: number, done: string[]): string[] {
	return getPassages(readings, step).filter((_passage, place) => !done.includes(`${step}.${place + 1}`));
}

/** The tick for a passage of a step. A day can have the same psalm in the morning and in the evening. */
export function getTick(readings: string[], step: number, passage: string, done: string[]): string {
	const ticks = getPassages(readings, step).flatMap((one, place) => (one === passage ? [`${step}.${place + 1}`] : []));
	return ticks.find((tick) => !done.includes(tick)) ?? ticks[0];
}

/** The next reading: what is open in the last step with a tick, else the step after it. No step before it is missing.
 * Null when the plan is finished. The twin of `get_next_reading` in `bibleit/plans/`. */
export function getNextReading(readings: string[], done: string[]): Reading | null {
	const steps = done.filter((tick) => isTick(readings, tick)).map((tick) => Number(tick.split(".")[0]));
	const last = steps.reduce((highest, step) => Math.max(highest, step), 0);
	const open = getOpen(readings, last, done);
	if (open.length) return { step: last, open };
	return last < readings.length ? { step: last + 1, open: getPassages(readings, last + 1) } : null;
}

/** Whether the plan has the passage of this tick. */
export function isTick(readings: string[], tick: string): boolean {
	const [step, place] = tick.split(".").map(Number);
	return place >= 1 && place <= getPassages(readings, step).length;
}

/** The passage of a step that holds this chapter, such as "MRK.4". */
export function findChapter(passages: string[], chapter: string): string | undefined {
	return passages.find((passage) => getChapters(passage).includes(chapter));
}

/** The chapters of a passage: "ROM.1" and "ROM.2" for "ROM.1-2". */
export function getChapters(passage: string): string[] {
	const { book, chapter, lastChapter } = readPassage(passage)!;
	return Array.from({ length: lastChapter - chapter + 1 }, (_, place) => `${book}.${chapter + place}`);
}

/** What to hear of a step when *chapter* plays, each chapter once. What has a tick is passed over, but not the passage
 * that plays: whoever reads along can be done before the voice. Empty when the step does not have the chapter. */
export function getHeard(readings: string[], step: number, done: string[], chapter: string): string[] {
	const passages = getPassages(readings, step);
	const played = findChapter(passages, chapter);
	const open = getOpen(readings, step, done);
	return played ? [...new Set(passages.filter((one) => one === played || open.includes(one)).flatMap(getChapters))] : [];
}

/** The name of a passage. A book that the Bible does not have keeps its code. */
export function getName(bible: Bible, passage: string): string {
	const read = readPassage(passage);
	return read && getBook(bible, read.book) ? getReference(bible, read) : passage;
}

/* A plan of one's own */

/* The limits of the server, in `bit_plan.py`. */
export const MOST_STEPS = 1500;
export const MOST_PASSAGES = 20;
export const LONGEST_READINGS = 60_000;
/** "Romans to Philemon", with "to" in English or in the language of the person, or with a sign between the two names. */
const DASHES = /\s*[-\u2013]\s*/;

/** The books that somebody typed, such as "Ruth, Romans to Philemon". What fits no book, or more than one, is in *unread*. */
export function readBooks(typed: string, bible: Bible, to: string): { books: string[]; unread: string[] } {
	const codes = bible.books.map((book) => book.code);
	const books: string[] = [];
	const unread: string[] = [];
	for (const part of typed.split(/[,;\n]/).map((one) => one.trim()).filter(Boolean)) {
		const names = [part.split(` ${to} `), part.split(" to "), part.split(DASHES)].find((names) => names.length === 2) ?? [part];
		const ends = names.map((name) => findBooks(name, bible)).filter((found) => found.length === 1).map(([code]) => codes.indexOf(code));
		if (ends.length < names.length || ends.at(-1)! < ends[0]) unread.push(part);
		else books.push(...codes.slice(ends[0], ends.at(-1)! + 1).filter((code) => !books.includes(code)));
	}
	return { books, unread };
}

/** The chapters of the books, *count* in each step. Chapters of one book in a row are one passage: "ROM.1-2". */
export function makeReadings(bible: Bible, books: string[], count: number): string[] {
	const chapters = books.flatMap((code) => Object.keys(getBook(bible, code)!.last_verses).map((number) => [code, number]));
	const steps = Array.from({ length: Math.ceil(chapters.length / count) }, (_, step) => chapters.slice(step * count, (step + 1) * count));
	return steps.map((step) => {
		const codes = [...new Set(step.map(([code]) => code))];
		return codes.map((code) => writeRun(code, step.filter((one) => one[0] === code).map(([, number]) => number))).join(" ");
	});
}

const writeRun = (code: string, numbers: string[]) => `${code}.${numbers[0]}${numbers.length > 1 ? `-${numbers.at(-1)}` : ""}`;

/** The readings that somebody wrote, one step in each line and ";" between two passages. *unread* has the numbers of the
 * lines that name no passage of this Bible. */
export function readLines(typed: string, bible: Bible): { readings: string[]; unread: number[] } {
	const lines = typed.split("\n").map((line) => line.trim());
	while (lines.at(-1) === "") lines.pop();
	const readings = lines.map((line) => line.split(";").map((part) => readOne(part, bible)));
	const unread = readings.flatMap((passages, place) => (passages.every(Boolean) ? [] : [place + 1]));
	return { readings: readings.map((passages) => passages.join(" ")), unread };
}

/** One passage that the Bible has. The name of a book alone stands for the whole book. */
function readOne(typed: string, bible: Bible): string | undefined {
	const found = findPassage(typed, bible);
	const book = found && getBook(bible, found);
	if (book) return writeRun(book.code, Object.keys(book.last_verses));
	const passage = readPassage(found);
	return passage && hasPassage(bible, passage) ? found : undefined;
}

/** The passages of one chapter that somebody can mean. A memory verse is no longer than that. */
export function findVerses(typed: string, bible: Bible): string[] {
	return findPassages(typed, bible).filter((passage) => {
		const read = readPassage(passage);
		return read && read.chapter === read.lastChapter && hasPassage(bible, read);
	});
}

/** The readings as text for a person to change. */
export function writeLines(readings: string[], bible: Bible): string {
	return readings.map((reading) => reading.split(" ").map((passage) => getName(bible, passage)).join("; ")).join("\n");
}
