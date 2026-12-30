// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The notes of one person on this phone: a copy of the rows on the server, and an outbox with what the server does not
// have yet. No text may get lost, whatever the signal, a second phone, a second window or a restored backup do.
// phone.test.ts plays thousands of stories, and shows for each rule here what is lost without it. So this file knows no
// Vue, no IndexedDB and no network: notes.ts gives it all of them.

import { addColor, dropColor, findColored, getRest, isColored } from "./colors.ts";

export interface Fields {
	passage: string;
	/** The code of the Bible in which the person wrote it. */
	bible: string;
	/** One color or more, see colors.ts. */
	color: string;
	note: string;
	removed: number;
}
export const EMPTY: Fields = { passage: "", bible: "", color: "", note: "", removed: 0 };

/** A note as the server has it. */
export interface Row {
	name: string;
	/** Such as "2026-12-24T10:00:00.000000", so that two of them compare as text. */
	modified: string;
	/** `modified` of the last versions, oldest first. */
	earlier: string[];
	fields: Fields;
}

/** A change that waits, with only the fields that changed. */
export interface Item {
	key: number;
	user: string;
	name: string;
	fields: Partial<Fields>;
	/** `modified` of the version that it changes. A new note has none. */
	base: string | null;
	/** From here on it stays as it is, because its answer can be lost. A newer change waits behind it. */
	wasSent: boolean;
	/** Why the server refused it. */
	reason: string;
}

/** What the person sees: the copy with all that waits over it. */
export interface Mark extends Fields {
	name: string;
	isWaiting: boolean;
	reason: string;
	/** When it last changed, such as "2026-12-24T10:00:00". */
	changed: string;
}

/** The box of an open note. *last* is the text that it showed or stored last. */
export interface Sheet {
	name: string | null;
	passage: string;
	bible: string;
	last: string;
	box: string;
	hasTyped: boolean;
}

export type Cursor = [modified: string, name: string];

/** Each function that writes is one transaction. The phone can stop after each of them. */
export interface Store {
	getItems(): Promise<Item[]>;
	writeItems(puts: Item[], leaves?: Item[]): Promise<void>;
	getRows(user: string): Promise<Row[]>;
	getRow(user: string, name: string): Promise<Row | undefined>;
	putRow(user: string, row: Row): Promise<void>;
	getCursor(user: string): Promise<Cursor | undefined>;
	putCursor(user: string, cursor: Cursor): Promise<void>;
	getUsers(): Promise<string[]>;
	/** Delete the rows and the cursor of a user, but for the rows with these names. */
	eraseRows(user: string, keep: Set<string>): Promise<void>;
}

/**
 * - later: no answer, an ended session or too many requests. The run ends.
 * - held: the server failed. Only this note waits.
 * - there: a new note exists already, or a changed one has another version by now.
 * - gone: the server does not have it.
 */
export type Answer<T> = { kind: "ok"; value: T } | { kind: "later" | "held" | "there" | "gone" } | { kind: "refused"; reason: string };

export interface Server {
	insert(name: string, fields: Partial<Fields>): Promise<Answer<Row>>;
	update(name: string, fields: Partial<Fields>, base: string): Promise<Answer<Row>>;
	get(name: string): Promise<Answer<Row>>;
	/** Rows after the cursor, oldest first, and with the last page a checksum over all rows. */
	getChanges(after: Cursor): Promise<Answer<{ rows: Row[]; checksum: number | null }>>;
	getNames(): Promise<Answer<Record<string, string>>>;
}

export interface PhoneOptions {
	user: string;
	store: Store;
	server: Server;
	/** Runs one task at a time, in all windows of this browser. No request runs in it. */
	lock: <T>(task: () => Promise<T>) => Promise<T>;
	/** Whether the session of the browser is still the one of this user. */
	hasSession: () => boolean;
	newName: () => string;
	/** A conflict made this second note. */
	onSecondNote?: (name: string) => void;
	/** How many versions a row names. */
	mostVersions?: number;
}

export const GUEST = "Guest";
/** Requests for one note in one run. */
const MOST_TRIES = 10;
const LATER = { kind: "later" } as const;
const START: Cursor = ["2000-01-01T00:01:00.000000", ""];

type Outcome = "done" | "held" | "later";
type Verses = Pick<Fields, "passage" | "bible">;

/** The mark on exactly these verses. A mark lies on them in every Bible, so one of another Bible counts too. */
export function findExact<Kind extends Verses>(marks: Kind[], { passage, bible }: Verses): Kind | undefined {
	const here = marks.filter((mark) => mark.passage === passage);
	return here.find((mark) => mark.bible === bible) ?? here[0];
}

export class Phone {
	readonly user: string;
	sheet: Sheet | null = null;
	protected readonly store: Store;
	protected readonly server: Server;
	protected readonly options: PhoneOptions;

	constructor(options: PhoneOptions) {
		this.options = options;
		this.user = options.user;
		this.store = options.store;
		this.server = options.server;
	}

	/* What is there */

	async getMarks(): Promise<Mark[]> {
		const [items, rows] = await Promise.all([this.getMyItems(), this.store.getRows(this.user)]);
		const marks = new Map<string, Mark>();
		for (const { name, fields, modified } of rows) marks.set(name, { ...fields, name, isWaiting: false, reason: "", changed: modified });
		for (const { key, name, fields, reason } of items) {
			marks.set(name, { ...(marks.get(name) ?? { ...EMPTY, name }), ...fields, isWaiting: true, reason, changed: writeLocalTime(key) });
		}
		return Array.from(marks.values()).filter((mark) => !mark.removed && (mark.color || mark.note));
	}

	async getMyItems(): Promise<Item[]> {
		return (await this.store.getItems()).filter((item) => item.user === this.user);
	}

	protected async getItems(name: string): Promise<Item[]> {
		return (await this.getMyItems()).filter((item) => item.name === name);
	}

	protected getRow(name: string): Promise<Row | undefined> {
		return this.store.getRow(this.user, name);
	}

	protected async getFields(name: string | null): Promise<Fields | null> {
		if (!name) return null;
		const [row, waiting] = [await this.getRow(name), await this.getItems(name)];
		if (!row && !waiting.length) return null;
		return Object.assign({ ...EMPTY }, row?.fields, ...waiting.map((item) => item.fields));
	}

	protected async makeItem(name: string, fields: Partial<Fields>, base: string | null): Promise<Item> {
		const last = (await this.store.getItems()).at(-1)?.key ?? 0;
		return { key: Math.max(Date.now(), last + 1), user: this.user, name, fields, base, wasSent: false, reason: "" };
	}

	/* What the person does */

	/**
	 * Give the verses this color, or take it away when all of them have it. The verses can lie in marks of other
	 * verses too. The answer is the name of the mark, if it is left.
	 */
	tapColor(name: string | null, verses: Verses, color: string): Promise<string | null> {
		return this.options.lock(async () => {
			const marks = await this.getMarks();
			// The person can tap twice before the screen knows the first mark.
			const mark = name ? marks.find((one) => one.name === name) : findExact(marks, verses);
			if (!isColored(marks, verses.passage, color)) {
				if (!mark) return this.startMark(verses, { color });
				await this.change(mark.name, { color: addColor(mark, color) });
				return mark.name;
			}

			const gone = new Set<string>();
			for (const one of findColored(marks, verses.passage, color)) if (await this.takeColor(one, verses, color)) gone.add(one.name);
			return mark && !gone.has(mark.name) ? mark.name : null;
		});
	}

	/** Take a color from these verses of a mark. Its other verses keep it. The answer says whether the mark is gone. */
	protected async takeColor(mark: Mark, verses: Verses, color: string): Promise<boolean> {
		// First what stays, because the phone can stop here.
		for (const passage of getRest(mark.passage, verses.passage)) await this.startMark({ passage, bible: mark.bible }, { color });
		const left = dropColor(mark, color);
		const isEmpty = !left && !this.getNoteUnderColor(mark);
		await this.change(mark.name, isEmpty ? { color: "", removed: 1 } : { color: left });
		return isEmpty;
	}

	/** The note of the phone's mark, and not of the box: the note of another device can have come in. */
	protected getNoteUnderColor(mark: Fields): string {
		return mark.note;
	}

	async openSheet(name: string | null, verses: Verses): Promise<Sheet> {
		const note = (await this.getFields(name))?.note ?? "";
		return (this.sheet = { name, passage: verses.passage, bible: verses.bible, last: note, box: note, hasTyped: false });
	}

	type(text: string): void {
		if (this.sheet) Object.assign(this.sheet, { box: text, hasTyped: true });
	}

	/** Store what was typed. When the phone no longer has the note that the sheet knows, it becomes a second note. */
	storeSheet(): Promise<void> {
		const sheet = this.sheet;
		return this.options.lock(() => this.storeTyped(sheet));
	}

	protected async storeTyped(sheet = this.sheet): Promise<void> {
		if (!sheet?.hasTyped) return;
		const mark = await this.getFields(sheet.name);
		const text = sheet.box;

		if (mark && this.hasNoteOfSheet(mark, sheet)) {
			const isEmpty = !text && !mark.color;
			await this.change(sheet.name!, isEmpty ? { note: "", removed: 1 } : { note: text });
			if (isEmpty) sheet.name = null;
		} else {
			sheet.name = text ? await this.startMark(sheet, { note: text }) : null;
		}
		sheet.last = text;
		// The person can type on while this is stored.
		sheet.hasTyped = sheet.box !== text;
	}

	protected hasNoteOfSheet(mark: Fields | null, sheet: Sheet): boolean {
		return mark !== null && !mark.removed && mark.note === sheet.last;
	}

	async closeSheet(): Promise<void> {
		const sheet = this.sheet;
		await this.storeSheet();
		// The person can open the next note while this one is stored.
		if (this.sheet === sheet) this.sheet = null;
	}

	protected async startMark({ passage, bible }: Verses, fields: Partial<Fields>): Promise<string> {
		const name = this.options.newName();
		await this.store.writeItems([await this.makeItem(name, { passage, bible, ...fields }, null)]);
		return name;
	}

	/** A change goes into the item that waits, but not into one that was sent. */
	protected async change(name: string, fields: Partial<Fields>): Promise<void> {
		const [waiting, row] = [await this.getItems(name), await this.getRow(name)];
		const item = waiting.at(-1);
		if (!item || item.wasSent) return this.store.writeItems([await this.makeItem(name, fields, row?.modified ?? null)]);

		const isUnknownThere = item.base === null && waiting.length === 1 && !row;
		if (fields.removed && isUnknownThere) return this.store.writeItems([], [item]);
		return this.store.writeItems([{ ...item, fields: { ...item.fields, ...fields }, reason: "" }]);
	}

	/** What a guest wrote on this phone becomes this person's, under the same names. */
	addGuestMarks(): Promise<void> {
		return this.options.lock(async () => {
			const items = (await this.store.getItems()).filter((item) => item.user === GUEST);
			await this.store.writeItems(items.map((item) => ({ ...item, user: this.user })));
		});
	}

	/* Sending */

	/** One run at a time, also with two windows: notes.ts sees to it. With no answer the run ends. */
	async send(): Promise<void> {
		const held = new Set<string>();
		const tries = new Map<string, number>();
		for (;;) {
			const item = await this.options.lock(() => this.takeNext(held));
			if (!item) return;
			const outcome = await this.sendItem(item);
			if (outcome === "later") return;
			// A server that says two things at once must not keep a phone busy for good.
			tries.set(item.name, (tries.get(item.name) ?? 0) + 1);
			if (outcome === "held" || tries.get(item.name) === MOST_TRIES) held.add(item.name);
		}
	}

	/** The next item, marked as sent just before its request leaves. */
	protected async takeNext(held: Set<string>): Promise<Item | undefined> {
		if (!this.options.hasSession()) return undefined;
		const next = (await this.getMyItems()).find((item) => !item.reason && !held.has(item.name));
		if (!next || next.wasSent) return next;
		const item = { ...next, wasSent: true };
		await this.store.writeItems([item]);
		return item;
	}

	protected async sendItem(item: Item): Promise<Outcome> {
		const { name, fields, base } = item;
		const answer = await this.ask(() => (base === null ? this.server.insert(name, fields) : this.server.update(name, fields, base)));
		if (answer.kind === "there") return this.compare(item);
		return this.takeAnswer(item, answer, (row) => this.finish(item, row));
	}

	/** Look who is signed in before a request, and again when its answer is there. */
	protected async ask<T>(request: () => Promise<Answer<T>>): Promise<Answer<T>> {
		if (!this.options.hasSession()) return LATER;
		const answer = await request();
		return this.options.hasSession() ? answer : LATER;
	}

	/** The note is there, or it has changed. An earlier try had arrived, or another phone was first. */
	protected async compare(item: Item): Promise<Outcome> {
		const answer = await this.ask(() => this.server.get(item.name));
		return this.takeAnswer(item, answer, async (row) => {
			if (await this.isConflict(item.name, row)) return this.keepBoth(item.name, row);
			const isThere = Object.entries(item.fields).every(([field, value]) => row.fields[field as keyof Fields] === value);
			return isThere ? this.finish(item, row) : this.goAgain(item, row);
		});
	}

	protected takeAnswer(item: Item, answer: Answer<Row>, take: (row: Row) => Promise<void>): Promise<Outcome> {
		return this.options.lock(async () => {
			if (answer.kind === "later" || answer.kind === "held") return answer.kind;
			// "Erase all" in another window took the item.
			if (!(await this.getItems(item.name)).some((other) => other.key === item.key)) return "done";
			if (answer.kind === "ok") await take(answer.value);
			else if (answer.kind === "refused") await this.refuse(item, answer.reason);
			else await this.startAgain(item);
			return "done";
		});
	}

	/** The server has it. The copy takes the row first. Then the item leaves, and what waits behind it changes this row. */
	protected async finish(item: Item, row: Row): Promise<void> {
		const behind = (await this.getItemsBehind(item)).map((other) => ({ ...other, base: row.modified }));
		await this.putRow(row);
		await this.store.writeItems(behind, [item]);
	}

	protected async getItemsBehind(item: Item): Promise<Item[]> {
		return (await this.getItems(item.name)).filter((other) => other.key !== item.key);
	}

	protected putRow(row: Row): Promise<void> {
		return this.store.putRow(this.user, row);
	}

	/** Only a color: the last one wins. The copy takes the row first, so nobody types over an old text. */
	protected async goAgain(item: Item, row: Row): Promise<void> {
		await this.putRow(row);
		await this.store.writeItems([{ ...item, base: row.modified, wasSent: false }]);
	}

	/** The server lost the note in a restore. It goes again as a new one, so it needs every field. */
	protected async startAgain(item: Item): Promise<void> {
		await this.join(item, (await this.getFields(item.name))!, null);
	}

	/** It stays, with its reason. What waits behind it goes into it, and then it goes out again. */
	protected async refuse(item: Item, reason: string): Promise<void> {
		const behind = await this.getItemsBehind(item);
		if (!behind.length) return this.store.writeItems([{ ...item, wasSent: false, reason }]);
		await this.join(item, Object.assign({}, item.fields, ...behind.map((other) => other.fields)), item.base);
	}

	/** What waits behind the item leaves in the same transaction. */
	protected async join(item: Item, fields: Partial<Fields>, base: string | null): Promise<void> {
		await this.store.writeItems([{ ...item, fields, base, wasSent: false }], await this.getItemsBehind(item));
	}

	/* Two notes in conflict */

	/** Whether one of two notes would take the other away. It looks at all that waits, also when only a color goes. */
	protected async isConflict(name: string, row: Row): Promise<boolean> {
		const [own, mark, waiting] = [await this.getRow(name), await this.getFields(name), await this.getItems(name)];
		const { note, removed } = row.fields;
		if (!mark || mark.note === note) return false;

		const written = waiting.flatMap((item) => item.fields.note ?? []);
		const known = [own?.fields.note ?? "", ...written];
		// The other phone wrote a note that this person never saw.
		if (note && !known.includes(note) && (written.length || mark.removed)) return true;
		// The other phone took the mark away, and the server would blank this note.
		if (removed && written.length) return true;
		return own !== undefined && !this.namesVersion(row, own);
	}

	/** Whether the row is a later version of the phone's own. A full list no longer names the oldest ones. */
	protected namesVersion(row: Row, own: Row): boolean {
		const isFull = row.earlier.length === (this.options.mostVersions ?? 20);
		return row.modified === own.modified || row.earlier.includes(own.modified) || (isFull && own.modified < row.earlier[0]);
	}

	/** The row of the server stays. The note of this phone waits as a second one before the copy takes the row. */
	protected async keepBoth(name: string, row: Row): Promise<void> {
		const second = await this.makeSecondNote((await this.getFields(name))!);
		await this.store.writeItems(second, await this.getItems(name));
		this.moveSheet(name, second);
		await this.putRow(row);
	}

	protected async makeSecondNote(fields: Fields): Promise<Item[]> {
		if (!fields.note) return [];
		const item = await this.makeItem(this.options.newName(), { ...fields, removed: 0 }, null);
		this.options.onSecondNote?.(item.name);
		return [item];
	}

	protected moveSheet(name: string, second: Item[]): void {
		if (second.length && this.sheet?.name === name) this.sheet.name = second[0].name;
	}

	/* Sync */

	/** Take page after page of what changed. When nothing waits, compare one number with the server. */
	async sync(): Promise<void> {
		// A slow save can come in late, so begin one minute earlier. Taking a row twice changes nothing.
		let after: Cursor = [goBackAMinute(((await this.store.getCursor(this.user)) ?? START)[0]), ""];
		let checksum: number | null = null;
		while (checksum === null) {
			const from = after;
			const answer = await this.ask(() => this.server.getChanges(from));
			if (answer.kind !== "ok") return;
			const { rows } = answer.value;
			for (const row of rows) await this.options.lock(() => this.take(row));
			const last = rows.at(-1);
			if (last) await this.store.putCursor(this.user, (after = [last.modified, last.name]));
			checksum = answer.value.checksum;
		}

		// A refused item waits for the person and not for the signal, so it does not count.
		if ((await this.getMyItems()).some((item) => !item.reason)) return;
		if (checksum !== getChecksum(await this.store.getRows(this.user))) await this.repair();
	}

	/** One row of the server. A note that waits is left out, and an older row never replaces a newer one. */
	protected async take(row: Row, isRepair = false): Promise<void> {
		const own = await this.getRow(row.name);
		if ((await this.waits(row.name)) || own?.modified === row.modified) return;
		if (own && row.modified < own.modified && !isRepair) return;
		if (own && own.fields.note !== row.fields.note && !this.namesVersion(row, own)) {
			const second = await this.makeSecondNote(own.fields);
			await this.store.writeItems(second);
			this.moveSheet(row.name, second);
		}
		await this.putRow(row);
	}

	protected async waits(name: string): Promise<boolean> {
		return (await this.getItems(name)).length > 0;
	}

	/** Phone and server hold different rows after a full sync: a restore, or the hour that comes twice in autumn. */
	protected async repair(): Promise<void> {
		const answer = await this.ask(() => this.server.getNames());
		if (answer.kind !== "ok") return;
		const names = answer.value;
		for (const [name, modified] of Object.entries(names)) {
			if ((await this.waits(name)) || (await this.getRow(name))?.modified === modified) continue;
			const row = await this.ask(() => this.server.get(name));
			if (row.kind === "later") return;
			if (row.kind === "ok") await this.options.lock(() => this.take(row.value, true));
		}
		for (const { name } of await this.store.getRows(this.user)) if (!(name in names)) await this.sendAgain(name);
	}

	/** The server lost this row, so it goes up as it stands on the phone. */
	protected sendAgain(name: string): Promise<void> {
		return this.options.lock(async () => {
			const row = await this.getRow(name);
			if (row && !(await this.waits(name))) await this.store.writeItems([await this.makeItem(name, row.fields, null)]);
		});
	}

	/* Who uses the phone */

	/** Erase the copies of everyone else. A row that something in the outbox changes stays: it holds the verse of a note. */
	async eraseOtherCopies(): Promise<void> {
		for (const user of await this.store.getUsers()) if (user !== this.user) await this.eraseCopy(user);
	}

	eraseCopy(user: string): Promise<void> {
		return this.options.lock(async () => {
			const items = (await this.store.getItems()).filter((item) => item.user === user && this.keepsRowOf(item));
			await this.store.eraseRows(user, new Set(items.map((item) => item.name)));
		});
	}

	protected keepsRowOf(_item: Item): boolean {
		return true;
	}
}

/** The stores for a browser that refuses its own. They last until the page closes. */
export class MemoryStore implements Store {
	items: Item[] = [];
	readonly rows = new Map<string, Map<string, Row>>();
	readonly cursors = new Map<string, Cursor>();

	async getItems(): Promise<Item[]> {
		return this.items;
	}

	async writeItems(puts: Item[], leaves: Item[] = []): Promise<void> {
		const gone = new Set([...puts, ...leaves].map((item) => item.key));
		this.items = [...this.items.filter((item) => !gone.has(item.key)), ...puts].sort((a, b) => a.key - b.key);
	}

	async getRows(user: string): Promise<Row[]> {
		return Array.from(this.rows.get(user)?.values() ?? []);
	}

	async getRow(user: string, name: string): Promise<Row | undefined> {
		return this.rows.get(user)?.get(name);
	}

	async putRow(user: string, row: Row): Promise<void> {
		if (!this.rows.has(user)) this.rows.set(user, new Map());
		this.rows.get(user)!.set(row.name, row);
	}

	async getCursor(user: string): Promise<Cursor | undefined> {
		return this.cursors.get(user);
	}

	async putCursor(user: string, cursor: Cursor): Promise<void> {
		this.cursors.set(user, cursor);
	}

	async getUsers(): Promise<string[]> {
		return Array.from(this.rows.keys());
	}

	async eraseRows(user: string, keep: Set<string>): Promise<void> {
		this.cursors.delete(user);
		const rows = this.rows.get(user);
		for (const name of rows?.keys() ?? []) if (!keep.has(name)) rows!.delete(name);
		if (!rows?.size) this.rows.delete(user);
	}
}

/** The key of an item is the time when it was made. */
function writeLocalTime(key: number): string {
	return new Date(key - new Date(key).getTimezoneOffset() * 60_000).toISOString().slice(0, 23);
}

function goBackAMinute(time: string): string {
	return `${new Date(Date.parse(`${time.slice(0, 19)}Z`) - 60_000).toISOString().slice(0, 19)}.000000`;
}

/** The twin of `bibleit.api.mine.get_checksum`. */
export function getChecksum(rows: Pick<Row, "name" | "modified">[]): number {
	return rows.reduce((sum, { name, modified }) => sum + getCrc32(`${name} ${modified}`), 0);
}

const CRC = Array.from({ length: 256 }, (_empty, byte) => {
	let value = byte;
	for (let bit = 0; bit < 8; bit++) value = value & 1 ? (value >>> 1) ^ 0xedb88320 : value >>> 1;
	return value;
});

/** Of a text with plain letters, digits and signs only. */
function getCrc32(text: string): number {
	let crc = -1;
	for (let place = 0; place < text.length; place++) crc = (crc >>> 8) ^ CRC[(crc ^ text.charCodeAt(place)) & 0xff];
	return (crc ^ -1) >>> 0;
}
