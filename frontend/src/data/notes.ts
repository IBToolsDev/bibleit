// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type UseStore, clear, createStore, get, promisifyRequest, set } from "idb-keyval";
import { computed, ref, shallowRef } from "vue";

import { ApiError, get as ask, getSessionUser, request, send } from "./api";
import { type Answer, type Cursor, type Fields, GUEST, type Item, type Mark, MemoryStore, Phone, type Row, type Server, type Store } from "./phone";
import { getToken, hasSession, person, readSession } from "./person";
import { keep, readKept } from "./settings";

// The notes and highlights of the person: phone.ts with the stores of the browser, the server and Vue.

export const COLORS = ["Yellow", "Green", "Blue", "Pink"];
const PATH = "resource/Bit Mark";
/** Words are sent when nothing was typed for this time. They are stored on the phone much sooner. */
const QUIET = 10_000;

/** In IndexedDB: what waits, and beside it a copy of what the server has, by user and name. */
class BrowserStore implements Store {
	private readonly outbox = createStore("bibleit-outbox", "items");
	private readonly mine = createStore("bibleit-mine", "rows");

	private write(store: UseStore, work: (rows: IDBObjectStore) => void): Promise<void> {
		return store("readwrite", (rows) => {
			work(rows);
			return promisifyRequest(rows.transaction);
		});
	}

	async getItems(): Promise<Item[]> {
		return this.outbox("readonly", (items) => promisifyRequest<Item[]>(items.getAll()));
	}
	async writeItems(puts: Item[], leaves: Item[] = []): Promise<void> {
		await this.write(this.outbox, (items) => {
			for (const { key } of leaves) items.delete(key);
			for (const item of puts) items.put(item, item.key);
		});
	}

	async getRows(user: string): Promise<Row[]> {
		const range = IDBKeyRange.bound(["row", user], ["row", user, []]);
		return this.mine("readonly", (rows) => promisifyRequest<Row[]>(rows.getAll(range)));
	}
	getRow(user: string, name: string): Promise<Row | undefined> {
		return get<Row>(["row", user, name], this.mine);
	}
	putRow(user: string, row: Row): Promise<void> {
		return set(["row", user, row.name], row, this.mine);
	}
	getCursor(user: string): Promise<Cursor | undefined> {
		return get<Cursor>(["cursor", user], this.mine);
	}
	putCursor(user: string, cursor: Cursor): Promise<void> {
		return set(["cursor", user], cursor, this.mine);
	}
	async getUsers(): Promise<string[]> {
		const keys = await this.mine("readonly", (rows) => promisifyRequest<IDBValidKey[]>(rows.getAllKeys()));
		return [...new Set((keys as string[][]).map((key) => key[1]))];
	}
	async eraseRows(user: string, names: Set<string>): Promise<void> {
		const gone = (await this.getRows(user)).filter((row) => !names.has(row.name));
		await this.write(this.mine, (rows) => {
			rows.delete(["cursor", user]);
			for (const { name } of gone) rows.delete(["row", user, name]);
		});
	}

	async clear(): Promise<void> {
		await Promise.all([clear(this.outbox), clear(this.mine)]);
	}
}

/* The server: Frappe's own REST for one note, and api/mine.py for the changes. */

type RawRow = Record<keyof Fields | "name" | "modified" | "earlier", string | number | null>;

/** Frappe leaves out an empty field, or gives null, and leaves out microseconds that are 0. */
function readRow(raw: Partial<RawRow>): Row {
	const [day, time] = String(raw.modified).split(/[ T]/);
	const getText = (field: keyof RawRow) => String(raw[field] ?? "");
	return {
		name: getText("name"),
		modified: `${day}T${time.includes(".") ? time : `${time}.000000`}`,
		earlier: getText("earlier").split("\n").filter(Boolean),
		fields: { passage: getText("passage"), bible: getText("bible"), color: getText("color"), note: getText("note"), removed: Number(raw.removed ?? 0) },
	};
}

async function answer<T>(work: () => Promise<T>): Promise<Answer<T>> {
	try {
		return { kind: "ok", value: await work() };
	} catch (error) {
		if (!(error instanceof ApiError)) throw error;
		const { status, type, message, isSessionEnded } = error;
		if (isSessionEnded) isEnded.value = true;
		if (isSessionEnded || [0, 401, 408, 429].includes(status)) return { kind: "later" };
		if (status >= 500) return { kind: "held" };
		if (status === 409 || type === "TimestampMismatchError") return { kind: "there" };
		if (status === 404) return { kind: "gone" };
		return { kind: "refused", reason: message };
	}
}

/** Send a change. When the token belongs to an older session, get the new one and send it once more. */
async function change(method: "POST" | "PUT", path: string, values: object): Promise<Answer<Row>> {
	return answer(async () => {
		const sendWith = async (isNew: boolean) => {
			const token = await getToken(isNew);
			// Somebody else is signed in now. Their account must not get this.
			if (token === undefined) throw new ApiError("", 0);
			return readRow((await send(method, path, values, token)).data as RawRow);
		};
		return sendWith(false).catch((error) => {
			if (error instanceof ApiError && error.type === "CSRFTokenError") return sendWith(true);
			throw error;
		});
	});
}

const server: Server = {
	async insert(name, fields) {
		const answered = await change("POST", PATH, { name, ...fields });
		return answered.kind === "gone" ? { kind: "held" } : answered;
	},
	update: (name, fields, base) => change("PUT", `${PATH}/${name}`, { ...fields, modified: base }),
	get: (name) => answer(async () => readRow((await request(`${PATH}/${name}`)).data as RawRow)),
	getChanges: (after) =>
		answer(async () => {
			const cursors = JSON.stringify({ "Bit Mark": after });
			const page = (await ask<Record<string, { rows: RawRow[]; checksum: number | null }>>("mine.get_changes", { cursors }, 120))["Bit Mark"];
			return { rows: page.rows.map(readRow), checksum: page.checksum };
		}),
	getNames: () => answer(() => ask<Record<string, string>>("mine.get_names", { kind: "Bit Mark" })),
};

/* One task at a time, in all windows of this browser. A page without HTTPS has no locks and only its own queue. */

const queues = new Map<string, Promise<unknown>>();
function runAlone<T>(name: string, task: () => Promise<T>): Promise<T> {
	if (navigator.locks) return navigator.locks.request(name, task) as Promise<T>;
	const run = (queues.get(name) ?? Promise.resolve()).then(task);
	queues.set(
		name,
		run.catch(() => {}),
	);
	return run;
}

/** A page without HTTPS has no crypto.randomUUID. */
function makeName(): string {
	const bytes = crypto.getRandomValues(new Uint8Array(16));
	bytes[6] = (bytes[6] & 0x0f) | 0x40;
	bytes[8] = (bytes[8] & 0x3f) | 0x80;
	const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
	return hex.replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/, "$1-$2-$3-$4-$5");
}

/* What the screens show */

/** All notes and highlights, the newest first. */
export const marks = shallowRef<Mark[]>([]);
/** What waits for a signal. What the server refused waits for the person. */
export const waitingCount = ref(0);
/** What another person left here when they signed out. It waits until they sign in. */
export const otherCount = ref(0);
/** The session of the person ended, so nothing is sent until they sign in again. */
export const isEnded = ref(false);
/** The browser refuses its storage, so notes of a guest last until the page closes. */
export const isStorageRefused = ref(false);
/** What a guest wrote here, for the question after a sign-in. */
export const guestCount = ref(0);
export const isGuest = computed(() => person.user === GUEST);

let store: Store = new BrowserStore();
let phone: Phone;

/** The names of notes that came out of a conflict. They say so until somebody edits them. */
const SECOND = "bibleit-second-notes";
export const secondNotes = ref(new Set(readKept<string[]>(SECOND) ?? []));
function keepSecondNotes(change: (names: Set<string>) => void): void {
	const names = new Set(secondNotes.value);
	change(names);
	secondNotes.value = names;
	keep(SECOND, [...names]);
}

/** Open the notes of the person, and keep them right from now on. */
export async function startNotes(): Promise<void> {
	readSession();
	await store.getItems().catch(() => {
		isStorageRefused.value = true;
		store = new MemoryStore();
	});
	phone = new Phone({
		user: person.user,
		store,
		server,
		hasSession,
		newName: makeName,
		lock: (task) => runAlone("bibleit-step", task),
		onSecondNote: (name) => keepSecondNotes((names) => names.add(name)),
	});
	await phone.eraseOtherCopies();
	await showNotes();

	const goOn = () => sendAndSync().catch(console.error);
	goOn();
	window.addEventListener("online", goOn);
	document.addEventListener("visibilitychange", () => {
		if (document.visibilityState === "hidden") return void storeTyped();
		// Somebody else signed in, in another window or another app of the site.
		if (readSession()) return window.location.reload();
		showNotes().then(goOn, console.error);
	});
	window.addEventListener("pagehide", () => storeTyped());
}

async function showNotes(): Promise<void> {
	marks.value = (await phone.getMarks()).sort((a, b) => (a.changed < b.changed ? 1 : -1));
	const items = await store.getItems();
	const count = (test: (item: Item) => boolean) => new Set(items.filter(test).map((item) => item.name)).size;
	waitingCount.value = isGuest.value ? 0 : count((item) => item.user === person.user && !item.reason);
	otherCount.value = count((item) => ![GUEST, person.user].includes(item.user));
	guestCount.value = count((item) => item.user === GUEST);
}

let running: Promise<void> | undefined;
let isWanted = false;
/** Send what waits, then take what changed elsewhere. A call during a run starts one more run after it. */
export async function sendAndSync(): Promise<void> {
	isWanted = true;
	running ??= (async () => {
		while (isWanted) {
			isWanted = false;
			await runAlone("bibleit-send", run);
		}
	})().finally(() => (running = undefined));
	return running;
}

async function run(): Promise<void> {
	if (isGuest.value) return;
	// A phone that closed the browser forgets this cookie and stays signed in. Any answer brings it back.
	if (!getSessionUser()) await answer(() => getToken(true));
	isEnded.value = getSessionUser() === GUEST;
	if (!hasSession()) return;
	await phone.send();
	await showNotes();
	await phone.sync();
	await showNotes();
}

/* What the person does */

type Verses = Pick<Mark, "passage" | "bible">;

/** The note or highlight on exactly these verses. */
export function findMark({ passage, bible }: Verses): Mark | undefined {
	const here = marks.value.filter((mark) => mark.passage === passage && mark.bible === bible);
	return here.find((mark) => !secondNotes.value.has(mark.name)) ?? here[0];
}

export async function tapColor(verses: Verses, color: string): Promise<void> {
	await phone.tapColor(findMark(verses)?.name ?? null, verses, color);
	await showNotes();
	sendAndSync().catch(console.error);
}

/** Open a note to write in it. The answer is its text. */
export async function openNote(name: string | null, verses: Verses): Promise<string> {
	return (await phone.openSheet(name, verses)).box;
}

let pause = 0;
let quiet = 0;
let firstTyped = 0;
/** Keep what was typed: at each pause of half a second, and every two seconds while somebody types on. */
export function typeNote(text: string): void {
	const now = Date.now();
	phone.type(text);
	firstTyped ||= now;
	clearTimeout(pause);
	pause = window.setTimeout(storeTyped, Math.max(0, Math.min(500, firstTyped + 2000 - now)));
	clearTimeout(quiet);
	quiet = window.setTimeout(() => sendAndSync().catch(console.error), QUIET);
}

async function storeTyped(): Promise<void> {
	clearTimeout(pause);
	firstTyped = 0;
	if (!phone.sheet?.hasTyped) return;
	const { name } = phone.sheet;
	await phone.storeSheet();
	if (name) keepSecondNotes((names) => names.delete(name));
	await showNotes();
}

/** Keep the last words and send them. */
export async function closeNote(): Promise<void> {
	clearTimeout(quiet);
	await storeTyped();
	await phone.closeSheet();
	sendAndSync().catch(console.error);
}

/** Make what a guest wrote here a part of the person's account. */
export async function addGuestMarks(): Promise<void> {
	await phone.addGuestMarks();
	await showNotes();
	sendAndSync().catch(console.error);
}

const DECLINED = "bibleit-not-mine";
/** Whether to ask about the notes of a guest: once for each person, and again when a guest has written more. */
export async function hasNewGuestMarks(): Promise<boolean> {
	if (isGuest.value) return false;
	const newest = await getNewestGuestKey();
	return newest > (readKept<Record<string, number>>(DECLINED)?.[person.user] ?? 0);
}

export async function declineGuestMarks(): Promise<void> {
	keep(DECLINED, { ...readKept<object>(DECLINED), [person.user]: await getNewestGuestKey() });
}

async function getNewestGuestKey(): Promise<number> {
	return Math.max(0, ...(await store.getItems()).filter((item) => item.user === GUEST).map((item) => item.key));
}

/** Delete the copy of the person who signs out. What waits stays until they sign in again. */
export async function forgetNotes(): Promise<void> {
	await phone.eraseCopy(person.user);
}

/** Delete every note on this phone, of everyone. */
export async function eraseNotes(): Promise<void> {
	if (store instanceof BrowserStore) await store.clear();
}
