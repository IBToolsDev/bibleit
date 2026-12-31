// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed, ref } from "vue";

import { get, isOffline } from "./api";
import { type Bible, getChapter } from "./bible";
import { findBible, getOwnBible } from "./boot";
import { getToday } from "./days";
import { keepInSync, makeStore } from "./kept";
import { keepChapter } from "./library";
import { person } from "./person";
import { GUEST } from "./phone";
import { getName } from "./readings";
import { EMPTY, type Learned, type Row, answer as getAnswer, begin, change, getDays, getValues, join, settle, takeRow, undo } from "./review";
import { answer, call, canSend, makeSync } from "./server";

// The verses that the person learns: review.ts with the storage of the browser, the server and Vue.

/** By a key such as "kjv/JHN.3.16". */
type Kept = Record<string, Learned>;

const store = makeStore<Kept>(
	"bibleit-memory",
	() => ({}),
	// Nobody has to say whose a verse is that is gone again.
	(kept) => Object.values(kept).map((one) => ({ ...one, at: isLearned(one) ? one.at : 0, isWaiting: Boolean(one.changes) })),
	(kept) => {
		for (const [key, learned] of Object.entries(kept)) {
			if (learned.changes) learned.row = null;
			else delete kept[key];
		}
		return Object.keys(kept).length > 0;
	},
);
const { all, own: kept, edit, readOwn } = store;
export const { waitingCount: waitingVerseCount, refusedCount: refusedVerseCount, otherCount: otherVerseCount, hasNewGuest: hasNewGuestVerses, declineGuest: declineGuestVerses } = store;

/* What the screens show */

/** A verse that the person learns. */
export interface Verse {
	key: string;
	passage: string;
	bible: string;
	step: number;
	/** The day on which it comes, which can be later than the day when it is due. */
	comes: string;
	reason: string;
}

const makeKey = (bible: string, passage: string) => `${bible}/${passage}`;
const isLearned = (one: Learned) => !getValues(one).removed;

/** The app can stay open overnight. */
export const today = ref(getToday());
/** All verses that the person learns, the next ones first. */
export const verses = computed<Verse[]>(() => {
	const learned = Object.entries(kept.value).filter(([, one]) => isLearned(one));
	const values = learned.map(([, one]) => getValues(one));
	const days = getDays(values, today.value);
	const list = learned.map(([key, { reason }], place) => {
		const [bible, passage] = key.split("/");
		const { step, due_on } = values[place];
		return { key, passage, bible, step, comes: days[place], reason, due_on };
	});
	return list.sort((a, b) => (`${a.comes} ${a.due_on}` < `${b.comes} ${b.due_on}` ? -1 : 1));
});
export const dueVerses = computed(() => verses.value.filter((verse) => verse.comes === today.value));
export const getVerse = (key: string): Verse | undefined => verses.value.find((verse) => verse.key === key);
/** The Bible of a verse, unless it is gone from the site. */
export const getBible = (verse: Verse): Bible | undefined => findBible(verse.bible);
/** Such as "KJV", also when it is gone. */
export const getBibleName = (verse: Verse): string => getBible(verse)?.short_title ?? verse.bible.toUpperCase();
/** Its name, from another Bible when its own is gone. */
export function getVerseName(verse: Verse): string {
	const bible = getBible(verse) ?? getOwnBible();
	return bible ? getName(bible, verse.passage) : verse.passage;
}
export const guestVerseCount = computed(() => Object.values(all.value[GUEST] ?? {}).filter(isLearned).length);

/* What the person does */

function save(key: string, work: (learned: Learned) => Learned): void {
	edit((own) => (own[key] = work(own[key] ?? EMPTY)));
	syncVerses();
}

/** Learn a passage. One that the person learns already stays as it is. The answer is its key. */
export function learn(bible: string, passage: string): string {
	const key = makeKey(bible, passage);
	if (!getVerse(key)) save(key, (learned) => change(learned, begin(getToday()), Date.now()));
	return key;
}

/** Keep an answer. What it gives takes the answer back, when it changed something. */
export function sayVerse(key: string, isKnown: boolean): (() => void) | undefined {
	const before = getValues(kept.value[key]);
	const changes = getAnswer(before, isKnown, getToday());
	if (!changes) return undefined;
	save(key, (learned) => change(learned, changes, Date.now()));
	return () => save(key, (learned) => change(learned, undo(before, changes), Date.now()));
}

export function setRemoved(key: string, removed: boolean): void {
	save(key, (learned) => change(learned, { removed }, Date.now()));
}

/** Go on with a verse in another Bible, because its own is gone from the site. */
export function moveVerse(key: string, bible: string): string {
	const moved = makeKey(bible, key.split("/")[1]);
	if (!getVerse(moved)) save(moved, (learned) => change(learned, getValues(kept.value[key]), Date.now()));
	setRemoved(key, true);
	return moved;
}

/* The server */

/** Show the verses of the person, and keep them right from now on. Call it when the session is known. */
export function startVerses(): void {
	store.start();
	keepInSync(syncVerses);
	const readClock = () => (today.value = getToday());
	document.addEventListener("visibilitychange", readClock);
	window.setInterval(readClock, 60_000);
}

/** Take what changed elsewhere, then send what waits. */
const syncVerses = makeSync("bibleit-memory", async () => {
	if (isOffline.value) return;
	if (await canSend()) await exchange();
	keepVerses();
});

/** Keep the chapters of the verses here. A slow download does not hold up what is sent. */
export const keepVerses = makeSync("bibleit-memory-ahead", async () => {
	for (const verse of verses.value) {
		const bible = getBible(verse);
		if (bible) await keepChapter(bible, getChapter(verse.passage)).catch(() => {});
	}
});

async function exchange(): Promise<void> {
	// First, so that a verse that is new only on this phone does not begin again on the server.
	const mine = await answer(() => get<Row[]>("memory.get_mine"));
	if (mine.kind !== "ok") return;

	const rows = new Map(mine.value.map((row) => [makeKey(row.bible, row.passage), row]));
	edit((own) => {
		for (const key of new Set([...rows.keys(), ...Object.keys(own)])) own[key] = takeRow(own[key] ?? EMPTY, rows.get(key) ?? null);
	});
	await sendAll();
}

async function sendAll(): Promise<void> {
	for (const [key, { changes, reason }] of Object.entries(readOwn())) {
		if (!changes || reason) continue;
		const [bible, passage] = key.split("/");
		const answered = await answer(() => call<Row>("memory.save_verse", { bible, passage, ...changes, last_said_on: changes.last_said_on || undefined, instead_of: changes.instead_of || undefined }));
		if (answered.kind === "later") return;
		edit((own) => {
			// Another window can end the session in the meantime.
			if (!own[key]) return;
			if (answered.kind === "ok") own[key] = settle(own[key], changes, answered.value);
			else if (answered.kind === "refused") own[key].reason = answered.reason;
		});
	}
}

/* Guests, and the end of a session */

/** Make what a guest learned here a part of the person's account. */
export function addGuestVerses(): void {
	edit((own, all) => {
		for (const [key, learned] of Object.entries(all[GUEST] ?? {})) if (isLearned(learned)) own[key] = join(own[key], learned);
		delete all[GUEST];
	});
	syncVerses();
}

export const forgetVerses = store.forget;
