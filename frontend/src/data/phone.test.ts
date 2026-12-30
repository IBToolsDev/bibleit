// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// Thousands of stories by chance. People color verses, write in an open sheet and take notes away, also while a request
// is on its way. Requests and answers get lost, the server fails for one note for a while and refuses a long one, and
// the phone stops between two writes. A second phone changes the same notes, the site goes back to a backup, the clock
// goes back, a session ends, and a family shares one phone, also in two windows.
//
// At the end each text that nobody typed over or took away stands on the server, on its verse and in the account of its
// writer. Nothing waits any more, and each phone holds the rows of the server.
//
//     STORIES=4000 node --test src/data/phone.test.ts

import assert from "node:assert/strict";
import { test } from "node:test";

import { type Answer, type Cursor, EMPTY, type Fields, GUEST, type Item, MemoryStore, Phone, type PhoneOptions, type Row, type Server, type Sheet, findExact, getChecksum } from "./phone.ts";

const STORIES = Number(process.env.STORIES ?? 100);
const VERSES = ["JHN.3.16", "PSA.23.1", "ROM.8.28"];
const TOO_LONG = "too long";
const PAGE = 3;

interface Case {
	phones?: number;
	/** Of the first phone. */
	windows?: number;
	/** Who use the first phone. The second one is Ann's alone. */
	people?: string[];
	hasOpenSheet?: boolean;
	hasRestore?: boolean;
	hasGuest?: boolean;
	clockGoesBack?: boolean;
	mostVersions?: number;
}

const CASES = {
	"one phone": {},
	"two phones": { phones: 2 },
	"one phone and a restore": { hasRestore: true },
	"two phones and a restore": { phones: 2, hasRestore: true },
	"two phones, a restore and a short list of versions": { phones: 2, hasRestore: true, mostVersions: 3 },
	"two phones, and the clock goes back": { phones: 2, clockGoesBack: true },
	"an open sheet": { hasOpenSheet: true },
	"an open sheet, two phones and a restore": { hasOpenSheet: true, phones: 2, hasRestore: true },
	"a family phone": { hasOpenSheet: true, people: ["ann", "ben"] },
	"a family phone, Ann's own and a restore": { hasOpenSheet: true, phones: 2, people: ["ann", "ben"], hasRestore: true },
	"two windows": { hasOpenSheet: true, windows: 2, people: ["ann", "ben"] },
	"a guest": { hasOpenSheet: true, phones: 2, hasGuest: true },
} satisfies Record<string, Case>;

/** Numbers by chance that are the same for the same seed. */
class Chance {
	private state: number;
	constructor(seed: number) {
		this.state = (seed + 1) * 0x9e3779b9;
	}
	next(): number {
		this.state = (this.state + 0x6d2b79f5) | 0;
		let mixed = Math.imul(this.state ^ (this.state >>> 15), 1 | this.state);
		mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
		return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
	}
	pick<T>(values: readonly T[]): T {
		return values[Math.floor(this.next() * values.length)];
	}
}

/** The window is gone. What stands in the stores stays. */
class Stopped extends Error {}

type ServerRow = Row & { owner: string };

class FakeServer {
	rows = new Map<string, ServerRow>();
	clock = 100;
	isWell = false;
	private saves = 0;
	private readonly failing = new Map<string, number>();
	private readonly chance: Chance;
	private readonly mostVersions: number;

	constructor(chance: Chance, mostVersions: number) {
		this.chance = chance;
		this.mostVersions = mostVersions;
	}

	insert(user: string, name: string, fields: Partial<Fields>): Answer<Row> {
		return this.rows.has(name) ? { kind: "there" } : this.save(user, name, { ...EMPTY, ...fields });
	}

	update(user: string, name: string, fields: Partial<Fields>, base: string): Answer<Row> {
		const old = this.rows.get(name);
		if (!old) return { kind: "gone" };
		if (old.owner !== user) return { kind: "refused", reason: "PermissionError" };
		return old.modified === base ? this.save(user, name, { ...old.fields, ...fields }, old) : { kind: "there" };
	}

	private save(owner: string, name: string, fields: Fields, old?: ServerRow): Answer<Row> {
		if (fields.removed) fields = { ...EMPTY, removed: 1 };
		else if (!fields.passage || fields.note.includes(TOO_LONG)) return { kind: "refused", reason: "ValidationError" };
		const earlier = old ? [...old.earlier, old.modified].slice(-this.mostVersions) : [];
		const row = { name, owner, modified: this.getTime(old), fields, earlier };
		this.rows.set(name, row);
		return { kind: "ok", value: row };
	}

	/** A slow save has a time from a little before its commit, but not from before the version that it changes. */
	private getTime(old?: Row): string {
		this.clock += this.chance.pick([0, 1, 1, 2]);
		const started = write(this.clock - this.chance.pick([0, 0, 0, 1, 2]), ++this.saves);
		return old && started.slice(0, 19) < old.modified.slice(0, 19) ? write(this.clock, this.saves) : started;
	}

	get(user: string, name: string): Answer<Row> {
		const row = this.rows.get(name);
		if (!row) return { kind: "gone" };
		return row.owner === user ? { kind: "ok", value: row } : { kind: "refused", reason: "PermissionError" };
	}

	getChanges(user: string, [modified, name]: Cursor): Answer<{ rows: Row[]; checksum: number | null }> {
		const own = this.getRowsOf(user);
		const isAfter = (row: Row) => row.modified > modified || (row.modified === modified && row.name > name);
		const rows = own.filter(isAfter).sort((a, b) => (a.modified + a.name < b.modified + b.name ? -1 : 1));
		return { kind: "ok", value: { rows: rows.slice(0, PAGE), checksum: rows.length <= PAGE ? getChecksum(own) : null } };
	}

	getNames(user: string): Answer<Record<string, string>> {
		return { kind: "ok", value: Object.fromEntries(this.getRowsOf(user).map((row) => [row.name, row.modified])) };
	}

	getRowsOf(user: string): ServerRow[] {
		return Array.from(this.rows.values()).filter((row) => row.owner === user);
	}

	/** One note can get a 5xx for a long time while the others work. */
	isFailing(name: string): boolean {
		if (this.isWell) return false;
		if (!this.failing.get(name) && this.chance.next() < 0.05) this.failing.set(name, this.chance.pick([1, 4, 15, 40]));
		this.failing.set(name, Math.max((this.failing.get(name) ?? 0) - 1, 0));
		return this.failing.get(name)! > 0;
	}
}

/** The clock ticks 20 seconds, so a sync goes back 3 ticks. The number of the save stands for the microseconds. */
function write(clock: number, save: number): string {
	const time = new Date(Date.UTC(2026, 11, 24) + clock * 20_000).toISOString().slice(0, 19);
	return `${time}.${String(save).padStart(6, "0")}`;
}

/** What the windows of one phone share. */
class Browser extends MemoryStore {
	session = { user: GUEST, number: 0 };
	/** Who signed in last. An ended session is not another person. */
	lastPerson = GUEST;
	isSending = false;
	isLocked = false;
	private readonly story: Story;

	constructor(story: Story) {
		super();
		this.story = story;
	}

	override async writeItems(puts: Item[], leaves: Item[] = []): Promise<void> {
		if (!puts.length && !leaves.length) return;
		await super.writeItems(puts, leaves);
		this.story.mayStop();
	}
	override async putRow(user: string, row: Row): Promise<void> {
		await super.putRow(user, row);
		this.story.mayStop();
	}
	override async eraseRows(user: string, keep: Set<string>): Promise<void> {
		const gone = (await this.getRows(user)).filter((row) => !keep.has(row.name));
		await super.eraseRows(user, keep);
		this.story.writeOff(gone);
		this.story.mayStop();
	}

	lock = async <T>(task: () => Promise<T>): Promise<T> => {
		assert.ok(!this.isLocked, "a step inside a step would wait for itself");
		this.isLocked = true;
		try {
			return await task();
		} finally {
			this.isLocked = false;
		}
	};
}

type PhoneClass = new (options: PhoneOptions, window: Window) => Phone;

class Window {
	phone!: Phone;
	readonly browser: Browser;
	readonly story: Story;
	private readonly phoneClass: PhoneClass;
	private token: object | null = null;

	constructor(story: Story, browser: Browser, phoneClass: PhoneClass) {
		this.story = story;
		this.browser = browser;
		this.phoneClass = phoneClass;
	}

	get user(): string {
		return this.phone.user;
	}

	/** The app opens for whoever signed in last. All other copies go. */
	async openApp(): Promise<void> {
		this.token = null;
		this.phone = this.makePhone();
		await this.phone.eraseOtherCopies();
	}

	private makePhone(): Phone {
		const { browser, story } = this;
		const user = browser.lastPerson;
		const server = story.server;
		const ask = <T>(request: () => Answer<T>, name?: string) => this.sendRequest(phone, request, name);
		const phone: Phone = new this.phoneClass(
			{
				user,
				store: browser,
				lock: browser.lock,
				hasSession: () => user !== GUEST && browser.session.user === user,
				newName: () => story.makeName(),
				mostVersions: story.mostVersions,
				server: {
					insert: async (name, fields) => (await this.renewToken(phone)) ?? ask(() => server.insert(browser.session.user, name, fields), name),
					update: async (name, fields, base) => (await this.renewToken(phone)) ?? ask(() => server.update(browser.session.user, name, fields, base), name),
					get: (name) => ask(() => server.get(browser.session.user, name), name),
					getChanges: (after) => ask(() => server.getChanges(browser.session.user, after)),
					getNames: () => ask(() => server.getNames(browser.session.user)),
				},
			},
			this,
		);
		return phone;
	}

	/** A write needs the token of the session, and that takes a request of its own. */
	private async renewToken(phone: Phone): Promise<Answer<Row> | undefined> {
		if (this.token === this.browser.session) return undefined;
		const answer = await this.sendRequest(phone, () => ({ kind: "ok", value: this.browser.session }));
		if (answer.kind !== "ok" || this.browser.session.user !== phone.user) return { kind: "later" };
		this.token = answer.value;
		return undefined;
	}

	private async sendRequest<T>(phone: Phone, request: () => Answer<T>, name?: string): Promise<Answer<T>> {
		const answer = await this.story.carry(this, request, name);
		if (this.phone !== phone) throw new Stopped();
		return answer;
	}

	async sendAndSync(): Promise<void> {
		if (!this.browser.isSending && this.browser.session.user === this.user && this.user !== GUEST) {
			this.browser.isSending = true;
			try {
				await this.phone.send();
			} finally {
				this.browser.isSending = false;
			}
		}
		await this.phone.sync();
	}

	async comeIntoView(): Promise<void> {
		const { session, lastPerson } = this.browser;
		if (![GUEST, this.user].includes(session.user) || lastPerson !== this.user) await this.openApp();
	}

	/** Somebody signs in, or with "Guest" signs out. */
	async signIn(user: string): Promise<void> {
		if (this.phone) await this.closeSheet();
		this.browser.session = { user, number: this.browser.session.number + 1 };
		this.browser.lastPerson = user;
		await this.openApp();
	}

	async storeSheet(): Promise<void> {
		if (this.phone.sheet?.hasTyped) this.story.writeDown(this, this.phone.sheet);
		await this.phone.storeSheet();
	}

	async closeSheet(): Promise<void> {
		await this.storeSheet();
		await this.phone.closeSheet();
	}
}

type Counts = Record<"lost" | "in another account" | "on another verse" | "items left" | "phones that differ" | "rows of another person", number>;

/** 80 steps by chance, then a good network and a well server until nothing waits. */
class Story {
	readonly server: FakeServer;
	readonly mostVersions: number;
	private readonly case: Case;
	private readonly people: string[];
	private readonly chance: Chance;
	private readonly browsers: Browser[];
	private readonly windows: Window[];
	private backup: Map<string, ServerRow> | null = null;
	/** Each text that was stored, with its writer and its verse. */
	private readonly texts = new Map<string, [writer: string, verse: string]>();
	/** Texts that a person typed over or took away, or that a restore took when no phone had them any more. */
	private readonly mayGo = new Set<string>();
	private takenByRestore = new Set<string>();
	private lastText = 0;
	private lastName = 0;
	private isOver = false;
	private isMeanwhile = false;
	private wasRestored = false;
	private wentBack = false;
	private strangeRows = 0;

	constructor(about: Case, seed: number, phoneClass: PhoneClass) {
		this.case = about;
		this.people = about.people ?? ["ann"];
		this.mostVersions = about.mostVersions ?? 20;
		this.chance = new Chance(seed);
		this.server = new FakeServer(this.chance, this.mostVersions);
		this.browsers = Array.from({ length: about.phones ?? 1 }, () => new Browser(this));
		const own = Array.from({ length: about.windows ?? 1 }, () => this.browsers[0]);
		this.windows = [...own, ...this.browsers.slice(1)].map((browser) => new Window(this, browser, phoneClass));
	}

	async play(): Promise<Counts> {
		for (const window of this.windows) await this.run(window, () => window.signIn("ann"));
		for (let step = 0; step < 80; step++) {
			await this.step(this.chance.pick(this.windows));
			for (const { rows } of this.browsers) {
				for (const [user, copy] of rows) for (const row of copy.values()) if ((row as ServerRow).owner !== user) this.strangeRows++;
			}
		}
		await this.finish();
		return this.count();
	}

	private async step(window: Window): Promise<void> {
		const luck = this.chance.next();
		if (luck < 0.5) await this.run(window, () => this.use(window));
		else if (luck < 0.9) {
			// The signal is back in every window, also in one that nobody looks at.
			for (const other of this.windows) {
				if (other === window || (other.browser === window.browser && luck < 0.7)) await this.run(other, () => other.sendAndSync());
			}
		} else if (luck < 0.95) this.changeServer();
		else if (window.browser === this.browsers[0]) await this.run(window, () => this.changePerson(window));
	}

	/** Do something in a window. When the phone stops in the middle, the app opens again. */
	private async run(window: Window, action: () => Promise<void>): Promise<void> {
		try {
			await action();
		} catch (error) {
			if (!(error instanceof Stopped)) throw error;
			await this.run(window, () => window.openApp());
		}
	}

	/** Take a request to the server and its answer back. People go on meanwhile. */
	async carry<T>(window: Window, request: () => Answer<T>, name?: string): Promise<Answer<T>> {
		if (this.isOver) return request();
		const luck = this.chance.next();
		let answer: Answer<T> = { kind: "later" };
		if (luck < 0.8) {
			const isFailing = name !== undefined && this.server.isFailing(name);
			// A gateway can say 502 although the work was done.
			if (!isFailing || this.chance.next() < 0.25) answer = request();
			if (isFailing) answer = { kind: "held" };
		}
		if (this.chance.next() < 0.25) await this.goOn(window);
		return luck > 0.65 ? { kind: "later" } : answer;
	}

	/** Meanwhile something else happens in a window of the same browser. */
	async goOn(window: Window): Promise<void> {
		if (this.isMeanwhile || this.isOver) return;
		this.isMeanwhile = true;
		await this.step(this.chance.pick(this.windows.filter((other) => other.browser === window.browser)));
		this.isMeanwhile = false;
	}

	mayStop(): void {
		if (!this.isOver && this.chance.next() < 0.03) throw new Stopped();
	}

	makeName(): string {
		return `${Math.floor(this.chance.next() * 1e9)}-${++this.lastName}`;
	}

	/** Each person comes back, in the first window of the first phone, and Ann on her own phone. */
	private getPeopleAtTheEnd(): [Window, string][] {
		const own = this.windows.slice(this.case.windows ?? 1);
		return [...this.people.map((person): [Window, string] => [this.windows[0], person]), ...own.map((window): [Window, string] => [window, "ann"])];
	}

	private async finish(): Promise<void> {
		this.isOver = this.server.isWell = true;
		for (const window of this.windows) {
			await window.comeIntoView();
			await window.closeSheet();
		}
		for (let round = 0; round < 6; round++) {
			for (const [window, person] of this.getPeopleAtTheEnd()) {
				await window.signIn(person);
				if (this.case.hasGuest) await window.phone.addGuestMarks();
				await window.sendAndSync();
				await this.shortenNotes(window);
			}
		}
	}

	/* What people do */

	async use(window: Window): Promise<void> {
		// Not when two windows stand side by side.
		if (this.chance.next() < 0.7) await window.comeIntoView();
		if (window.user === GUEST && !this.case.hasGuest) return;
		const { phone } = window;
		const luck = this.chance.next();
		if (!phone.sheet) {
			const verses = { passage: this.chance.pick(VERSES), bible: this.lastText % 2 ? "bsb" : "kjv" };
			const names = (await phone.getMarks()).filter((mark) => mark.passage === verses.passage).map((mark) => mark.name);
			const name = names.length ? this.chance.pick(names.sort()) : null;
			if (luck < 0.35) {
				await phone.tapColor(name, verses, this.chance.pick(["Yellow", "Yellow", "Blue"]));
				return;
			}
			await phone.openSheet(name, verses);
			await this.type(window);
			if (!this.case.hasOpenSheet) await window.closeSheet();
		} else if (luck < 0.6) await this.type(window);
		else if (luck < 0.75) phone.sheet.name = await phone.tapColor(phone.sheet.name, phone.sheet, "Yellow");
		else await window.closeSheet();
	}

	/** Text is stored at each pause. A stop before it takes the last words along. */
	private async type(window: Window): Promise<void> {
		const luck = this.chance.next();
		const text = luck < 0.15 ? "" : this.makeText(luck > 0.92 ? TOO_LONG : "");
		if (!text) this.mayGo.add(window.phone.sheet!.last);
		window.phone.type(text);
		if (this.chance.next() < 0.7) await window.storeSheet();
	}

	private makeText(extra = ""): string {
		return `text ${++this.lastText} ${extra}`;
	}

	/** The person reads why a note was refused, and writes a shorter one. */
	private async shortenNotes(window: Window): Promise<void> {
		const { phone } = window;
		for (const mark of (await phone.getMarks()).filter((one) => one.reason)) {
			await phone.openSheet(mark.name, mark);
			phone.type(this.makeText());
			await window.closeSheet();
		}
	}

	private async changePerson(window: Window): Promise<void> {
		const luck = this.people.length === 1 && !this.case.hasGuest ? 1 : this.chance.next();
		if (luck < 0.4) await window.signIn(GUEST);
		else if (luck < 0.6) window.browser.session = { user: GUEST, number: window.browser.session.number + 1 };
		if (this.chance.next() < 0.8) {
			await window.signIn(this.chance.pick(this.people));
			if (this.case.hasGuest) await window.phone.addGuestMarks();
		}
	}

	/** The night when the clocks go back, a backup or a restore. */
	private changeServer(): void {
		if (this.case.clockGoesBack && !this.wentBack) {
			this.server.clock -= 25;
			this.wentBack = true;
		}
		if (!this.case.hasRestore) return;
		if (!this.backup) this.backup = new Map(this.server.rows);
		else if (!this.wasRestored) {
			const newer = Array.from(this.server.rows.values());
			this.server.rows = new Map(this.backup);
			this.wasRestored = true;
			const kept = new Set(Array.from(this.backup.values(), (row) => row.fields.note));
			this.takenByRestore = new Set(newer.map((row) => row.fields.note).filter((note) => !kept.has(note)));
			this.writeOff(newer);
		}
	}

	/* The books */

	writeDown({ user }: Window, { box, last, passage }: Sheet): void {
		if (box) this.texts.set(box, [user === GUEST ? "ann" : user, passage]);
		if (last && last !== box) this.mayGo.add(last);
	}

	/** These rows go. After a restore nobody can bring back a text that stands on no phone any more. */
	writeOff(rows: Row[]): void {
		const onPhones = new Set<string>();
		for (const browser of this.browsers) {
			for (const { fields } of browser.items) if (fields.note) onPhones.add(fields.note);
			for (const copy of browser.rows.values()) for (const { fields } of copy.values()) onPhones.add(fields.note);
		}
		for (const { fields } of rows) if (this.takenByRestore.has(fields.note) && !onPhones.has(fields.note)) this.mayGo.add(fields.note);
	}

	private async count(): Promise<Counts> {
		const kept = Array.from(this.server.rows.values()).filter((row) => row.fields.note);
		const notes = new Set(kept.map((row) => row.fields.note));
		const counts: Counts = {
			lost: Array.from(this.texts.keys()).filter((text) => !notes.has(text) && !this.mayGo.has(text)).length,
			"in another account": kept.filter((row) => this.texts.get(row.fields.note)?.[0] !== row.owner).length,
			"on another verse": kept.filter((row) => this.texts.get(row.fields.note)?.[1] !== row.fields.passage).length,
			"items left": this.browsers.reduce((sum, browser) => sum + browser.items.length, 0),
			"phones that differ": 0,
			"rows of another person": this.strangeRows,
		};
		for (const [window, person] of this.getPeopleAtTheEnd()) {
			await window.signIn(person);
			await window.sendAndSync();
			const [here, there] = [await window.browser.getRows(person), this.server.getRowsOf(person)].map((rows) =>
				JSON.stringify(rows.map(({ name, modified, fields }) => [name, modified, fields]).sort()),
			);
			if (here !== there) counts["phones that differ"]++;
		}
		return counts;
	}
}

async function runCase(about: Case, phoneClass: PhoneClass, stories = STORIES): Promise<Partial<Counts>> {
	const total: Partial<Counts> = {};
	for (let seed = 0; seed < stories; seed++) {
		const counts = await new Story(about, seed, phoneClass).play();
		for (const [kind, count] of Object.entries(counts)) if (count) total[kind as keyof Counts] = (total[kind as keyof Counts] ?? 0) + count;
	}
	return total;
}

for (const [title, about] of Object.entries(CASES)) {
	test(`nothing is lost: ${title}`, async () => assert.deepEqual(await runCase(about, Phone), {}));
}

/* Phones that leave one rule out. When one of them loses nothing, these stories cannot see that rule. */

const MISTAKES: [rule: string, about: keyof typeof CASES, phoneClass: PhoneClass][] = [
	[
		"the copy takes the row before the item leaves",
		"an open sheet",
		class extends Phone {
			protected override async finish(item: Item, row: Row) {
				const behind = (await this.getItemsBehind(item)).map((other) => ({ ...other, base: row.modified }));
				await this.store.writeItems(behind, [item]);
				await this.putRow(row);
			}
		},
	],
	[
		"a second note waits before the old items leave",
		"two phones",
		class extends Phone {
			protected override async keepBoth(name: string, row: Row) {
				const second = await this.makeSecondNote((await this.getFields(name))!);
				await this.store.writeItems([], await this.getItems(name));
				await this.putRow(row);
				await this.store.writeItems(second);
			}
		},
	],
	[
		"what waits behind goes into the item in one transaction",
		"an open sheet",
		class extends Phone {
			protected override async join(item: Item, fields: Partial<Fields>, base: string | null) {
				await this.store.writeItems([], await this.getItemsBehind(item));
				await super.join(item, fields, base);
			}
		},
	],
	[
		"an item that was sent stays as it is",
		"one phone",
		class extends Phone {
			protected override async change(name: string, fields: Partial<Fields>) {
				const item = (await this.getItems(name)).at(-1);
				if (!item?.wasSent) return super.change(name, fields);
				await this.store.writeItems([{ ...item, fields: { ...item.fields, ...fields } }]);
			}
		},
	],
	[
		"another version is compared, and does not mean that ours arrived",
		"two phones",
		class extends Phone {
			protected override async isConflict() {
				return false;
			}
			protected override goAgain(item: Item, row: Row) {
				return this.finish(item, row);
			}
		},
	],
	[
		"the copy takes the row before an item goes again",
		"a guest",
		class extends Phone {
			protected override async goAgain(item: Item, row: Row) {
				await this.store.writeItems([{ ...item, base: row.modified, wasSent: false }]);
			}
		},
	],
	[
		"a color can be in conflict too",
		"two phones",
		class extends Phone {
			protected override async isConflict(name: string, row: Row) {
				return "note" in (await this.getItems(name))[0].fields && super.isConflict(name, row);
			}
		},
	],
	[
		"a note wins over a phone that took it away",
		"two phones",
		class extends Phone {
			protected override async isConflict(name: string, row: Row) {
				return !row.fields.removed && super.isConflict(name, row);
			}
		},
	],
	[
		"a note that the server lost goes with every field",
		"one phone and a restore",
		class extends Phone {
			protected override async startAgain(item: Item) {
				await this.store.writeItems([{ ...item, base: null }]);
			}
		},
	],
	[
		"a newer change frees a refused note",
		"one phone",
		class extends Phone {
			protected override refuse(item: Item, reason: string) {
				return this.store.writeItems([{ ...item, reason }]);
			}
			protected override async takeNext(held: Set<string>) {
				const refused = (await this.getMyItems()).filter((item) => item.reason).map((item) => item.name);
				return super.takeNext(new Set([...held, ...refused]));
			}
		},
	],
	[
		"a row names the versions that it replaced",
		"one phone and a restore",
		class extends Phone {
			protected override namesVersion() {
				return true;
			}
		},
	],
	[
		"a sync leaves out what waits",
		"two phones",
		class extends Phone {
			protected override async waits() {
				return false;
			}
		},
	],
	[
		"the sheet looks whether the phone still has its note",
		"an open sheet, two phones and a restore",
		class extends Phone {
			protected override hasNoteOfSheet(mark: Fields | null) {
				return mark !== null;
			}
		},
	],
	[
		"a color looks at the note of the phone, and not at the box",
		"a guest",
		class extends Phone {
			protected override getNoteUnderColor(mark: Fields) {
				return this.sheet ? this.sheet.box : mark.note;
			}
		},
	],
	[
		"a tap on a color runs alone",
		"an open sheet",
		class extends Phone {
			protected override async change(name: string, fields: Partial<Fields>) {
				const item = (await this.getItems(name)).at(-1);
				if ("color" in fields) await this.storeTyped();
				if (!item || item.wasSent) return super.change(name, fields);
				await this.store.writeItems([{ ...item, fields: { ...item.fields, ...fields }, reason: "" }]);
			}
		},
	],
	[
		"sending a lost row again runs alone",
		"two phones and a restore",
		class extends Phone {
			private readonly window: Window;
			constructor(options: PhoneOptions, window: Window) {
				super(options);
				this.window = window;
			}
			protected override async sendAgain(name: string) {
				const [row, waits] = [await this.getRow(name), await this.waits(name)];
				await this.window.story.goOn(this.window);
				if (row && !waits) await this.store.writeItems([await this.makeItem(name, row.fields, null)]);
			}
		},
	],
	[
		"a row stays while something waits to change it",
		"a family phone",
		class extends Phone {
			protected override keepsRowOf() {
				return false;
			}
		},
	],
	[
		"the row of a refused item stays too",
		"a family phone",
		class extends Phone {
			protected override keepsRowOf(item: Item) {
				return !item.reason;
			}
		},
	],
	[
		"each request and each answer looks who is signed in",
		"two windows",
		class extends Phone {
			constructor(options: PhoneOptions, window: Window) {
				super({ ...options, hasSession: () => options.user !== GUEST && window.browser.session.user !== GUEST });
			}
		},
	],
];

for (const [rule, about, phoneClass] of MISTAKES) {
	test(`needed: ${rule}`, async () => {
		for (let seed = 0; seed < 4000; seed++) {
			const counts = await new Story(CASES[about], seed, phoneClass).play();
			if (Object.values(counts).some(Boolean)) return;
		}
		assert.fail("nothing was lost without this rule");
	});
}

test("a note that is opened while another one closes keeps its words", async () => {
	const store = new MemoryStore();
	let count = 0;
	const lock = async <T>(task: () => Promise<T>) => {
		await new Promise((resolve) => setTimeout(resolve, 5));
		return task();
	};
	const phone = new Phone({ user: "ann", store, server: {} as Server, hasSession: () => false, newName: () => `note ${++count}`, lock });
	await phone.openSheet(null, { passage: "JHN.3.16", bible: "kjv" });
	phone.type("First");
	const closing = phone.closeSheet();
	await phone.openSheet(null, { passage: "JHN.3.17", bible: "kjv" });
	phone.type("Second");
	await closing;
	phone.type("Second note");
	await phone.closeSheet();
	assert.deepEqual((await phone.getMarks()).map((mark) => `${mark.passage} ${mark.note}`).sort(), ["JHN.3.16 First", "JHN.3.17 Second note"]);
});

test("a mark that was made in one Bible is the mark of these verses in every Bible", async () => {
	const verses = { passage: "JHN.3.16", bible: "kjv" };
	let count = 0;
	const phone = new Phone({ user: "ann", store: new MemoryStore(), server: {} as Server, hasSession: () => false, newName: () => `mark ${++count}`, lock: (task) => task() });
	const getMarks = async () => (await phone.getMarks()).map((mark) => `${mark.name} ${mark.bible} ${mark.passage} ${mark.color}`);
	const tapInOther = (color: string) => phone.tapColor(null, { ...verses, bible: "bsb" }, color);

	await phone.tapColor(null, verses, "Yellow");
	assert.equal(await tapInOther("Blue"), "mark 1");
	assert.deepEqual(await getMarks(), ["mark 1 kjv JHN.3.16 Yellow Blue"]);
	await tapInOther("Yellow");
	assert.deepEqual(await getMarks(), ["mark 1 kjv JHN.3.16 Blue"]);
	assert.equal(await tapInOther("Blue"), null);
	assert.deepEqual(await getMarks(), []);
});

test("of two marks on the same verses the one of the open Bible comes first", () => {
	const marks = [{ name: "a", passage: "JHN.3.16", bible: "kjv" }, { name: "b", passage: "JHN.3.16", bible: "bsb" }, { name: "c", passage: "JHN.3.17", bible: "web" }];
	const find = (passage: string, bible: string) => findExact(marks, { passage, bible })?.name;
	assert.deepEqual([find("JHN.3.16", "kjv"), find("JHN.3.16", "bsb"), find("JHN.3.16", "web"), find("JHN.3.17", "kjv"), find("JHN.3.18", "kjv")], ["a", "b", "a", "c", undefined]);
});

test("the checksum is the one of the server", () => {
	// zlib.crc32(b"a 2026-12-24T10:00:00.000000") + zlib.crc32(b"b 2026-12-24T10:00:00.000001") in Python
	const rows = [
		{ name: "a", modified: "2026-12-24T10:00:00.000000" },
		{ name: "b", modified: "2026-12-24T10:00:00.000001" },
	];
	assert.equal(getChecksum(rows), 2246227909);
});
