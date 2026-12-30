// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type Passage, readPassage, writePassage } from "./passages.ts";

// The colors of highlights. A mark names one or more of them, with a space between, and several marks can lie on one
// verse. The server holds the same four in `bit_mark.py`.

export const COLORS = ["Yellow", "Green", "Blue", "Pink"];

interface Colored {
	passage: string;
	color: string;
}

export const hasColor = (mark: Colored, color: string): boolean => mark.color.split(" ").includes(color);

/** In one order, so that two phones write the same colors in the same way. */
export const addColor = (mark: Colored, color: string): string => COLORS.filter((one) => one === color || hasColor(mark, one)).join(" ");
export const dropColor = (mark: Colored, color: string): string => COLORS.filter((one) => one !== color && hasColor(mark, one)).join(" ");

/** The marks with this color that lie on any of these verses. */
export function findColored<Kind extends Colored>(marks: Kind[], passage: string, color: string): Kind[] {
	return marks.filter((mark) => hasColor(mark, color) && getOverlap(mark.passage, passage));
}

/** Whether the color lies on every one of these verses, in one mark or in several. */
export function isColored(marks: Colored[], passage: string, color: string): boolean {
	let open = [passage];
	for (const mark of findColored(marks, passage, color)) open = open.flatMap((one) => getRest(one, mark.passage));
	return !open.length;
}

/** What is left of a passage in one chapter without the verses of another one: nothing, one passage or two. */
export function getRest(passage: string, taken: string): string[] {
	const overlap = getOverlap(passage, taken);
	if (!overlap) return [passage];
	const whole = readPassage(passage)!;
	const rest: string[] = [];
	if (whole.verse! < overlap.verse!) rest.push(writePassage({ ...whole, lastVerse: overlap.verse! - 1 }));
	if (whole.lastVerse! > overlap.lastVerse!) rest.push(writePassage({ ...whole, verse: overlap.lastVerse! + 1 }));
	return rest;
}

function getOverlap(first: string, second: string): Passage | null {
	const [one, other] = [readPassage(first), readPassage(second)];
	if (!one?.verse || !other?.verse) return null;
	const [verse, lastVerse] = [Math.max(one.verse, other.verse), Math.min(one.lastVerse!, other.lastVerse!)];
	return one.book === other.book && one.chapter === other.chapter && verse <= lastVerse ? { ...one, verse, lastVerse } : null;
}
