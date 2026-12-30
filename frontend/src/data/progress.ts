// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// What a person has read of a plan, on this phone: the row of the server, and over it the changes that the server does not
// have yet. A change names the state that it wants, so it can come twice, and two phones that tick add up. This file knows
// no Vue, no storage and no network: plans.ts gives it all of them.

/** A row as `plans.get_mine` and `plans.save_progress` give it. */
export interface Row {
	plan: string;
	/** Ticks with a space between two: "1.1 1.2 2.1". */
	done: string;
	/** Such as "2026-12-30", or "". */
	last_read_on: string;
	removed: boolean;
	/** Such as "2026-12-24T10:00:00.000000", so that two of them compare as text. */
	modified: string;
}

export interface Changes {
	/** True for a tick that the server should have, false for one that it should not have. */
	ticks: Record<string, boolean>;
	/** The day on which the person read last. */
	on?: string;
	/** Whether the person stopped the plan. */
	removed?: boolean;
}

export interface Progress {
	row: Row | null;
	changes: Changes | null;
	/** Why the server refused the changes. They wait until the next one. */
	reason: string;
	/** When this phone changed it last, in milliseconds. */
	at: number;
}

export const EMPTY: Progress = { row: null, changes: null, reason: "", at: 0 };

export function getDone({ row, changes }: Progress): string[] {
	const ticks = new Set(row?.done.split(" ").filter(Boolean));
	for (const [tick, isDone] of Object.entries(changes?.ticks ?? {})) {
		if (isDone) ticks.add(tick);
		else ticks.delete(tick);
	}
	return [...ticks];
}

export const isStopped = ({ row, changes }: Progress): boolean => changes?.removed ?? Boolean(row?.removed);

export const getLastDay = ({ row, changes }: Progress): string => changes?.on ?? row?.last_read_on ?? "";

/** The one that was read or started last comes first. */
export function compare(a: Progress, b: Progress): number {
	const getKey = (one: Progress) => [getLastDay(one) || one.row?.modified.slice(0, 10) || "9", String(one.at).padStart(15, "0"), one.row?.modified ?? ""].join(" ");
	return getKey(a) < getKey(b) ? 1 : -1;
}

/** Add a change of the person. */
export function change(progress: Progress, changes: Changes, at: number): Progress {
	const { ticks, ...others } = progress.changes ?? { ticks: {} };
	return { ...progress, changes: { ...others, ...changes, ticks: { ...ticks, ...changes.ticks } }, reason: "", at };
}

/** The server has *sent* now, and gave *row*. What the person changed in the meantime still waits. */
export function settle(progress: Progress, sent: Changes, row: Row): Progress {
	if (!progress.changes) return { ...progress, row, reason: "" };
	const { ticks, on, removed } = progress.changes;
	const left: Changes = { ticks: Object.fromEntries(Object.entries(ticks).filter(([tick, isDone]) => sent.ticks[tick] !== isDone)) };
	if (on !== sent.on) left.on = on;
	if (removed !== sent.removed) left.removed = removed;
	return { ...progress, row, changes: isEmpty(left) ? null : left, reason: "" };
}

const isEmpty = ({ ticks, on, removed }: Changes) => !Object.keys(ticks).length && on === undefined && removed === undefined;

/** Take what the server has. When that is older than the copy here, or gone, somebody restored a backup: then what this
 * phone knows goes up again. */
export function takeRow(progress: Progress, row: Row | null): Progress {
	const known = progress.row;
	if (!known || (row && row.modified >= known.modified)) return { ...progress, row };

	const there = { ...EMPTY, row };
	const [here, others] = [getDone(progress), getDone(there)];
	const ticks: Changes["ticks"] = {};
	for (const tick of here) if (!others.includes(tick)) ticks[tick] = true;
	for (const tick of others) if (!here.includes(tick)) ticks[tick] = false;
	const changes: Changes = { ticks };
	if (getLastDay(progress) > getLastDay(there)) changes.on = getLastDay(progress);
	if (!row || isStopped(progress) !== isStopped(there)) changes.removed = isStopped(progress);
	return { ...progress, row, changes: isEmpty(changes) ? null : changes, reason: "" };
}

/** What a guest read here, added to what the person has. A plan that one of the two reads goes on. */
export function join(own: Progress | undefined, guest: Progress): Progress {
	const ticks = Object.fromEntries(getDone(guest).map((tick) => [tick, true]));
	const day = getLastDay(guest);
	const isOver = isStopped(guest) && (!own || isStopped(own));
	return change(own ?? EMPTY, { ticks, removed: isOver, ...(day && day > getLastDay(own ?? EMPTY) ? { on: day } : {}) }, guest.at);
}
