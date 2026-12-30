// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { addDays } from "./days.ts";

// When a learned verse comes back, and what of it is on this phone: the row of the server, and over it the changes that
// the server does not have yet. This file knows no Vue, no storage and no network: memory.ts gives it all of them.

/** The days until a verse comes back, by its step. Step 0 is a new verse. */
export const WAITS = [0, 1, 3, 7, 14, 30, 60, 120];
/** So many verses come in one day. The others come the day after. */
export const MOST = 5;

interface Values {
	step: number;
	/** Such as "2026-12-30". */
	due_on: string;
	/** The day of the last answer, or "". */
	last_said_on: string;
	removed: boolean;
}
/** A row as `memory.get_mine` and `memory.save_verse` give it. */
export interface Row extends Values {
	passage: string;
	bible: string;
	/** Such as "2026-12-24T10:00:00.000000", so that two of them compare as text. */
	modified: string;
}
/** Whether the person took the verse away is in it only when they did that, or learn it again. */
export type Changes = Partial<Values>;

export interface Learned {
	row: Row | null;
	changes: Changes | null;
	/** Why the server refused the changes. They wait until the next one. */
	reason: string;
	/** When this phone changed it last, in milliseconds. */
	at: number;
}

export const EMPTY: Learned = { row: null, changes: null, reason: "", at: 0 };

export function getValues({ row, changes }: Learned): Values {
	const { step = 0, due_on = "", last_said_on = "", removed = false } = { ...row, ...changes };
	return { step, due_on, last_said_on, removed };
}

/** A new verse is due at once. */
export const begin = (today: string): Changes => ({ step: 0, due_on: today, removed: false });

/** What "I knew it" and "Not yet" change, or nothing. Whoever says a verse once more before it is due only practices. */
export function answer({ step, due_on, last_said_on }: Values, isKnown: boolean, today: string): Changes | null {
	const isPractice = isKnown ? due_on > today : last_said_on === today && due_on === addDays(today, 1);
	if (isPractice) return null;
	// "Not yet" never leads back to a new verse.
	const next = isKnown ? Math.min(step + 1, WAITS.length - 1) : Math.max(step - 1, Math.min(step, 1));
	// Whoever flies west has the same day twice.
	const said = last_said_on > today ? last_said_on : today;
	return { step: next, due_on: addDays(today, isKnown ? WAITS[next] : 1), last_said_on: said };
}

/** The places of the verses that come today: the most overdue first, and with those of this morning five at most. */
export function getDue(verses: Values[], today: string): number[] {
	const said = verses.filter((verse) => verse.last_said_on === today).length;
	const due = verses.flatMap(({ due_on }, place) => (due_on <= today ? [{ place, due_on }] : []));
	due.sort((a, b) => (a.due_on < b.due_on ? -1 : a.due_on > b.due_on ? 1 : a.place - b.place));
	return due.slice(0, Math.max(0, MOST - said)).map(({ place }) => place);
}

/** Add a change of the person. */
export function change(learned: Learned, changes: Changes, at: number): Learned {
	return { ...learned, changes: { ...learned.changes, ...changes }, reason: "", at };
}

/** The server has *sent* now, and gave *row*. What the person changed in the meantime still waits. */
export function settle(learned: Learned, sent: Changes, row: Row): Learned {
	const isSame = JSON.stringify(learned.changes) === JSON.stringify(sent);
	return { ...learned, row, changes: isSame ? null : learned.changes, reason: "" };
}

/** Take what the server has. When that is older than the copy here, or gone, somebody restored a backup: then what this
 * phone knows goes up again. */
export function takeRow(learned: Learned, row: Row | null): Learned {
	const known = learned.row;
	if (!known || (row && row.modified >= known.modified)) return { ...learned, row };
	return { ...learned, row, changes: getValues(learned), reason: "" };
}

/** What a guest learned here, added to what the person has. The later answer counts. */
export function join(own: Learned | undefined, guest: Learned): Learned {
	const [here, there] = [getValues(own ?? EMPTY), getValues(guest)];
	if (own && !here.removed && there.last_said_on <= here.last_said_on) return own;
	return change(own ?? EMPTY, there, guest.at);
}
