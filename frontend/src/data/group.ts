// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { addDays, countDays } from "./days.ts";
import { type Plan, type Reading, getNextReading, getOpen, getPassages, isTick } from "./readings.ts";

// A group of people who read together, as a phone sees it. The place of a group has its twin in `bibleit/groups.py`,
// and `bibleit/tests/cases/groups.json` tests both. This file knows no Vue, no storage and no network.

export interface GroupVerse {
	passage: string;
	bible: string;
	/** The day by which the group learns it. */
	learn_by: string;
}
export interface Member {
	name: string;
	first_name: string;
	is_leader: boolean;
	is_me: boolean;
}
/** A group as `groups.write_group` gives it. Only a leader gets the last three. */
export interface Group {
	name: string;
	title: string;
	version: number;
	/** What the ticks of its people hang on. A new list of readings has a new one. */
	progress_key: string;
	/** Each with its day: "2027-01-05 MRK.4 MRK.5". */
	readings: string[];
	/** The last step that the group read together, or 0 for a group that goes by the days. */
	read_together: number;
	/** The last step that it read together before it went by its days again. */
	read_before: number;
	verses: GroupVerse[];
	leaders: string[];
	is_leader: boolean;
	shows_reading: boolean;
	join_key?: string;
	members?: Member[];
	/** Who has finished a step, and how many others there are. */
	finished?: { step: number; names: string[]; others: number }[];
}

/** The group has come to this step, or goes back to it from the step *instead_of*. */
export interface Together {
	progress_key: string;
	step: number;
	instead_of?: number;
	on?: string;
}

export const isGroupKey = (name: string): boolean => /^[0-9a-f]{16}$/.test(name);

export const getDay = (line: string): string => line.slice(0, 10);

/** The readings as a plan has them, so that the rest of the app reads with a group as with a plan. */
export function getGroupPlan({ progress_key, title, readings }: Group): Plan {
	return { name: progress_key, title, about: "", pace: "Day", readings: readings.map((line) => line.slice(11)), removed: false, modified: "" };
}

/** The step where a group is: after the last one that it read together, else the first one that is not over yet. */
export function getPlace({ readings, read_together }: Pick<Group, "readings" | "read_together">, today: string): number {
	if (read_together) return read_together + 1;
	const place = readings.findIndex((line) => getDay(line) >= today);
	return (place < 0 ? readings.length : place) + 1;
}

/** What the leader tapped with no signal counts here at once. */
export function applyTogether(group: Group, waiting: Together[]): Group {
	let { read_together } = group;
	for (const { progress_key, step, instead_of } of waiting) {
		const isNext = instead_of === undefined ? step > read_together : instead_of === read_together;
		if (isNext && progress_key === group.progress_key) read_together = step;
	}
	return { ...group, read_together, finished: read_together ? [] : group.finished };
}

/** A person's own ticks, with those of every step that the group read together. */
export function addTogether({ readings, read_together, read_before }: Group, plan: Plan, own: string[]): string[] {
	const together = readings.slice(0, Math.max(read_together, read_before)).flatMap((_line, place) => getPassages(plan.readings, place + 1).map((_passage, one) => `${place + 1}.${one + 1}`));
	return [...new Set([...own, ...together])];
}

/** Where a person is: after their own last reading, and without one where the group is. */
export function getGroupReading(group: Group, own: string[], today: string): Reading | null {
	const plan = getGroupPlan(group);
	const done = addTogether(group, plan, own);
	if (own.some((tick) => isTick(plan.readings, tick))) return getNextReading(plan.readings, done);
	const step = Math.max(getPlace(group, today), group.read_before + 1);
	return step <= plan.readings.length ? { step, open: getOpen(plan.readings, step, done) } : null;
}

/** The verse that the group learns now: the first one that is not over, else the last one. */
export function getVersePlace(verses: GroupVerse[], today: string): number {
	const place = verses.findIndex((verse) => verse.learn_by >= today);
	return place < 0 ? verses.length - 1 : place;
}

/* What a leader changes */

/** The readings of a plan with their days. */
export function dateReadings(readings: string[], pace: Plan["pace"], first: string): string[] {
	return readings.map((reading, place) => `${addDays(first, place * (pace === "Week" ? 7 : 1))} ${reading}`);
}

/** The day for one more reading or verse: as far from the last one as that is from the one before, or else a week. */
export function getNextDay(days: string[], today: string): string {
	const [before, last] = days.slice(-2);
	const next = last ? addDays(last, countDays(before, last) || 7) : addDays(before ?? today, 7);
	return next < today ? addDays(today, 7) : next;
}

/** Give one of the *days* another date. With *isAll* every later one moves as far. */
export function moveDay(days: string[], place: number, day: string, isAll: boolean): string[] {
	const by = countDays(days[place], day);
	return days.map((one, at) => (at === place || (isAll && at > place) ? addDays(one, by) : one));
}

export const isInOrder = (days: string[]): boolean => days.every((day, place) => !place || days[place - 1] <= day);
