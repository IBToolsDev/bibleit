// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type ComputedRef, type ShallowRef, computed, reactive, shallowRef } from "vue";

import { person } from "./person";
import { GUEST } from "./phone";
import { keep, readKept } from "./settings";

// Small records of the person in localStorage, by user: plans.ts and memory.ts. A change is stored there before the
// finger is off the button.

/** What the counts and questions need to know of a record. */
interface State {
	/** The server does not have it yet. */
	isWaiting: boolean;
	/** Why the server refused it. */
	reason: string;
	/** When this device changed it last, in milliseconds. */
	at: number;
}

export interface Store<T> {
	/** What everybody has here, by user. */
	all: ShallowRef<Record<string, T>>;
	own: ComputedRef<T>;
	/** Change what is kept here, beginning with what another window has stored last. */
	edit(work: (own: T, all: Record<string, T>) => void): void;
	/** What the person has, also when another window has just changed it. */
	readOwn(): T;
	/** Changes that wait for a signal. What the server refused waits for the person. */
	waitingCount: ComputedRef<number>;
	refusedCount: ComputedRef<number>;
	/** What another person left here when they signed out. */
	otherCount: ComputedRef<number>;
	/** Whether to ask about what a guest has here: once for each person, and again when a guest has added more. */
	hasNewGuest(): boolean;
	declineGuest(): void;
	/** Show from now on what other windows store. The copies of people who are not signed in go. */
	start(): void;
	/** Delete the copy of the person who signs out. */
	forget(): void;
}

/** The stores that did not fit into the storage of the browser, so they last until the page closes. */
const unstored = reactive(new Set<string>());
export const isStorageFull = computed(() => unstored.size > 0);

/** *dropSent* deletes what the server has, and leaves what waits. Its answer is whether something is left. */
export function makeStore<T extends object>(key: string, makeEmpty: () => T, getStates: (kept: T) => State[], dropSent: (kept: T) => boolean): Store<T> {
	/** Holds everything when the browser refuses its storage, or when that is full. */
	let memory: Record<string, T> | null = null;
	/** A copy from an older version of the app can have less in it. */
	const fill = (kept: Record<string, T>) => Object.fromEntries(Object.entries(kept).map(([user, one]) => [user, { ...makeEmpty(), ...one }]));
	const readAll = (): Record<string, T> => (memory ? structuredClone(memory) : fill(readKept<Record<string, T>>(key) ?? {}));

	const all = shallowRef(readAll());
	const own = computed(() => all.value[person.user] ?? makeEmpty());
	const store = (next: Record<string, T>) => {
		memory = keep(key, next) ? null : next;
		if (memory) unstored.add(key);
		else unstored.delete(key);
		all.value = next;
	};
	const forget = (isGoing: (user: string) => boolean) => {
		const next = readAll();
		for (const user of Object.keys(next).filter(isGoing)) if (!dropSent(next[user])) delete next[user];
		store(next);
	};
	const isAnother = (user: string) => ![GUEST, person.user].includes(user);
	const isUnsent = (one: State) => one.isWaiting && !one.reason;

	const declined = `${key}-declined`;
	const getNewestOfGuest = () => Math.max(0, ...getStates(all.value[GUEST] ?? makeEmpty()).map(({ at }) => at));

	return {
		all,
		own,
		edit(work) {
			const next = readAll();
			work((next[person.user] ??= makeEmpty()), next);
			store(next);
		},
		readOwn: () => readAll()[person.user] ?? makeEmpty(),
		waitingCount: computed(() => (person.user === GUEST ? 0 : getStates(own.value).filter(isUnsent).length)),
		refusedCount: computed(() => getStates(own.value).filter((one) => one.isWaiting && one.reason).length),
		otherCount: computed(() => {
			const others = Object.keys(all.value).filter(isAnother);
			return others.flatMap((user) => getStates(all.value[user])).filter((one) => one.isWaiting).length;
		}),
		hasNewGuest: () => person.user !== GUEST && getNewestOfGuest() > (readKept<Record<string, number>>(declined)?.[person.user] ?? 0),
		declineGuest: () => void keep(declined, { ...readKept<object>(declined), [person.user]: getNewestOfGuest() }),
		start() {
			forget(isAnother);
			window.addEventListener("storage", (event) => event.key === key && (all.value = readAll()));
		},
		forget: () => forget((user) => user === person.user),
	};
}

/** Send and take now, and each time that the signal or the person comes back. */
export function keepInSync(sync: () => void): void {
	sync();
	window.addEventListener("online", sync);
	document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && sync());
}
