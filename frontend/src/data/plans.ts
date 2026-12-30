// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed, ref, shallowRef } from "vue";

import { ApiError, get, isOffline } from "./api";
import { getOwnBible } from "./boot";
import { loadBook } from "./library";
import { person } from "./person";
import { GUEST } from "./phone";
import { type Changes, EMPTY, type Progress, type Row, change as addChange, compare, getDone, getLastDay, isStopped, join, settle, takeRow } from "./progress";
import { type Plan, type Reading, findChapter, getNextReading, getOpen, getPassages } from "./readings";
import { answer, canSend, change, makeName, runAlone } from "./server";
import { keep, readKept } from "./settings";

// The reading plans of the person: progress.ts with the storage of the browser, the server and Vue. Plans are small, so
// they lie in localStorage, where a tick is stored before the finger is off the button.

/** A plan that the person made. */
interface OwnPlan {
	plan: Plan;
	isWaiting: boolean;
	/** Why the server refused it. */
	reason: string;
	at: number;
}
interface Kept {
	progress: Record<string, Progress>;
	own: Record<string, OwnPlan>;
}
/** What everybody has here, by user. */
type All = Record<string, Kept>;

/** A plan that the site offers, as `plans.get_offered` gives it. */
export type Offered = Pick<Plan, "name" | "title" | "about" | "pace"> & { count: number };

/** What `plans.get_mine` answers. */
interface Mine {
	progress: Row[];
	plans: Plan[];
	/** `modified` of the plans of others that the person follows. */
	followed: Record<string, string>;
	reminder: Reminder | null;
}
interface Reminder {
	hour: number | null;
	time_zone: string | null;
}

const ALL = "bibleit-plans";
const TEXTS = "bibleit-plan-texts";
const OFFERED = "bibleit-offered";
const CHOSEN = "bibleit-chosen-reading";
/** So many readings of each plan are on the phone for a day with no signal. */
const AHEAD = 7;

/* What this device keeps */

/** Holds everything when the browser refuses its storage, or when that is full. */
let memory: All | null = null;
const readAll = (): All => (memory ? structuredClone(memory) : (readKept<All>(ALL) ?? {}));

const all = shallowRef<All>(readAll());
const kept = computed<Kept>(() => all.value[person.user] ?? { progress: {}, own: {} });
/** The plans of others that somebody opened here. */
const texts = shallowRef<Record<string, Plan>>(readKept(TEXTS) ?? {});
export const offered = shallowRef<Offered[]>(readKept(OFFERED) ?? []);
/** Plans that are no longer on the site. */
const gone = ref(new Set<string>());

/** Change what is kept here, beginning with what another window has stored last. */
function edit(work: (own: Kept, all: All) => void): void {
	const next = readAll();
	work((next[person.user] ??= { progress: {}, own: {} }), next);
	memory = keep(ALL, next) ? null : next;
	all.value = next;
}

function keepTexts(next: Record<string, Plan>): void {
	texts.value = next;
	keep(TEXTS, next);
}

/* What the screens show */

export const getPlan = (name: string): Plan | undefined => kept.value.own[name]?.plan ?? texts.value[name];
export const isGone = (name: string): boolean => gone.value.has(name) && !getPlan(name);
export const getProgress = (name: string): Progress | undefined => kept.value.progress[name];
export const isOwn = (name: string): boolean => name in kept.value.own;
/** Why the server refused the plan or what was read of it. */
export const getReason = (name: string): string => kept.value.own[name]?.reason || kept.value.progress[name]?.reason || "";
/** Whether the plan is only on this device, so that nobody else can open its address. */
export const isOnlyHere = (name: string): boolean => Boolean(kept.value.own[name]?.isWaiting);

export interface Running {
	name: string;
	plan: Plan | undefined;
	next: Reading | null;
}
/** The plans that the person has not stopped. The one that they read last comes first. */
export const running = computed<Running[]>(() =>
	Object.entries(kept.value.progress)
		.filter(([, progress]) => !isStopped(progress))
		.sort(([, a], [, b]) => compare(a, b))
		.map(([name, progress]) => {
			const plan = getPlan(name);
			return { name, plan, next: plan ? getNextReading(plan.readings, getDone(progress)) : null };
		}),
);
export const ownPlans = computed(() => Object.values(kept.value.own).map((own) => own.plan).filter((plan) => !plan.removed));

const countOf = ({ progress, own }: Kept, test: (one: { isWaiting: boolean; reason: string }) => boolean) =>
	[...Object.values(own), ...Object.values(progress).map((one) => ({ isWaiting: Boolean(one.changes), reason: one.reason }))].filter(test).length;
/** Changes that wait for a signal. */
export const waitingPlanCount = computed(() => (person.user === GUEST ? 0 : countOf(kept.value, (one) => one.isWaiting && !one.reason)));
/** What another person left here when they signed out. */
export const otherPlanCount = computed(() => {
	const others = Object.entries(all.value).filter(([user]) => ![GUEST, person.user].includes(user));
	return others.reduce((count, [, one]) => count + countOf(one, ({ isWaiting }) => isWaiting), 0);
});
/** The plans that a guest reads or made here. */
export const guestPlanCount = computed(() => {
	const { progress, own } = all.value[GUEST] ?? { progress: {}, own: {} };
	return new Set([...Object.keys(progress), ...Object.keys(own)]).size;
});
/** The email a day, or null on a site that sends none. */
export const reminder = ref<Reminder | null>(null);

/* What the person does */

function changeProgress(name: string, changes: Changes): void {
	edit(({ progress }) => (progress[name] = addChange(progress[name] ?? EMPTY, changes, Date.now())));
	syncPlans().catch(console.error);
}

/** Start a plan, or go on with one that was stopped. */
export function startPlan(name: string, fromBeginning = false): void {
	const done = fromBeginning ? getDone(getProgress(name) ?? EMPTY) : [];
	changeProgress(name, { ticks: Object.fromEntries(done.map((tick) => [tick, false])), removed: false });
}

export function stopPlan(name: string): void {
	changeProgress(name, { ticks: {}, removed: true });
}

/** Tick passages as read, which also starts the plan, or take their ticks away. */
export function tick(name: string, ticks: string[], isDone: boolean): void {
	const changes: Changes = { ticks: Object.fromEntries(ticks.map((one) => [one, isDone])) };
	changeProgress(name, isDone ? { ...changes, on: getToday(), removed: false } : changes);
}

/** Make a plan or change it. The answer is its name. */
export function savePlan(values: Omit<Plan, "name" | "modified" | "removed">, name = makeName(), removed = false): string {
	edit(({ own }) => {
		const modified = own[name]?.plan.modified ?? "";
		own[name] = { plan: { ...values, name, removed, modified }, isWaiting: true, reason: "", at: Date.now() };
	});
	syncPlans().catch(console.error);
	return name;
}

/** The day on this device, such as "2026-12-30". */
function getToday(): string {
	const now = new Date();
	return [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((part) => String(part).padStart(2, "0")).join("-");
}

export const hasReadToday = (name: string): boolean => getLastDay(getProgress(name) ?? EMPTY) === getToday();

/** The passage of this day for a person with no plan. Everyone has the same one. */
export function getPassageOfToday(plan: Plan): string {
	const day = Math.floor((Date.now() - new Date().getTimezoneOffset() * 60_000) / 86_400_000);
	return plan.readings[day % plan.readings.length];
}

/* Reading with a plan */

interface Step {
	plan: string;
	step: number;
}
export interface Current extends Step {
	passage: string;
	tick: string;
}

/** The step that the person opened last. It comes before the next readings of all plans. */
const chosen = ref<Step | null>(readKept(CHOSEN));
/** The step that is read to its end, while its last chapter is still open. */
export const finished = ref<Current | null>(null);

export function choose(plan: string, step: number): void {
	chosen.value = { plan, step };
	finished.value = null;
	keep(CHOSEN, chosen.value);
}

const getOpenPassages = ({ plan, step }: Step): string[] => {
	return getOpen(getPlan(plan)?.readings ?? [], step, getDone(getProgress(plan) ?? EMPTY));
};

/** The reading that this chapter belongs to, when the person has not ticked it yet. */
export function findReading(chapter: string): Current | undefined {
	const steps = running.value.flatMap(({ name, next }) => (next ? [{ plan: name, step: next.step }] : []));
	for (const { plan, step } of chosen.value ? [chosen.value, ...steps] : steps) {
		const passage = findChapter(getOpenPassages({ plan, step }), chapter);
		if (!passage) continue;
		const place = getPassages(getPlan(plan)!.readings, step).indexOf(passage) + 1;
		return { plan, step, passage, tick: `${step}.${place}` };
	}
	return undefined;
}

/** Tick a passage. The answer is the next one of the same step, if there is one. */
export function finish(current: Current): string | undefined {
	tick(current.plan, [current.tick], true);
	const [next] = getOpenPassages(current);
	if (next) choose(current.plan, current.step);
	else finished.value = current;
	return next;
}

export function undoFinish(): void {
	const { plan, step, tick: last } = finished.value!;
	tick(plan, [last], false);
	choose(plan, step);
}

/* The server */

/** Get a plan of somebody else, or its newest text. False when it is no longer on the site. */
export async function loadPlan(name: string): Promise<boolean> {
	if (isOwn(name)) return true;
	try {
		const plan = await get<Plan>("plans.get_plan", { name });
		gone.value.delete(name);
		keepTexts({ ...texts.value, [name]: plan });
		return true;
	} catch (error) {
		if (!(error instanceof ApiError && error.status === 404)) throw error;
		forgetText(name);
		return false;
	}
}

function forgetText(name: string): void {
	gone.value.add(name);
	const { [name]: _gone, ...others } = texts.value;
	keepTexts(others);
}

export async function loadOffered(): Promise<void> {
	offered.value = await get<Offered[]>("plans.get_offered");
	keep(OFFERED, offered.value);
}

/** Show the plans of the person, and keep them right from now on. Call it when the session is known. */
export function startPlans(): void {
	const goOn = () => syncPlans().catch(console.error);
	goOn();
	window.addEventListener("online", goOn);
	document.addEventListener("visibilitychange", () => document.visibilityState === "visible" && goOn());
	window.addEventListener("storage", ({ key }) => key === ALL && (all.value = readAll()));
}

let isRunning: Promise<void> | undefined;
let isWanted = false;
/** Send what waits, then take what changed elsewhere. A call during a run starts one more run after it. */
export async function syncPlans(): Promise<void> {
	isWanted = true;
	isRunning ??= (async () => {
		while (isWanted) {
			isWanted = false;
			await runAlone("bibleit-plans", run);
		}
	})().finally(() => (isRunning = undefined));
	return isRunning;
}

async function run(): Promise<void> {
	if (isOffline.value) return;
	if (person.user === GUEST) await loadTexts(running.value.map(({ name }) => name));
	else if (await canSend()) await exchange();
	await keepAhead();
}

async function exchange(): Promise<void> {
	if (!(await sendAll())) return;
	const mine = await answer(() => get<Mine>("plans.get_mine"));
	if (mine.kind !== "ok") return;

	takeMine(mine.value);
	await sendAll();
	const { followed } = mine.value;
	for (const { name } of running.value) if (!isOwn(name) && !(name in followed)) forgetText(name);
	await loadTexts(Object.keys(followed).filter((name) => texts.value[name]?.modified !== followed[name]));

	reminder.value = mine.value.reminder;
	const { hour, time_zone } = mine.value.reminder ?? {};
	if (hour != null && time_zone !== getTimeZone()) await saveReminder(hour);
}

async function loadTexts(names: string[]): Promise<void> {
	for (const name of names) await answer(() => loadPlan(name));
}

function takeMine({ progress, plans }: Mine): void {
	edit((here) => {
		const rows = new Map(progress.map((row) => [row.plan, row]));
		for (const name of new Set([...rows.keys(), ...Object.keys(here.progress)])) {
			here.progress[name] = takeRow(here.progress[name] ?? EMPTY, rows.get(name) ?? null);
		}

		const there = new Map(plans.map((plan) => [plan.name, plan]));
		for (const [name, own] of Object.entries(here.own)) {
			const isNewer = own.plan.modified > (there.get(name)?.modified ?? "");
			// Older on the server than here: somebody restored a backup.
			if (isNewer) own.isWaiting = true;
		}
		for (const [name, plan] of there) {
			if (!here.own[name]?.isWaiting) here.own[name] = { plan, isWaiting: false, reason: "", at: here.own[name]?.at ?? 0 };
		}
	});
}

/** Send every change. False when the server cannot be reached now. */
async function sendAll(): Promise<boolean> {
	for (const [name, own] of Object.entries(readKeptOwn().own)) {
		if (own.isWaiting && !own.reason && !(await sendPlan(name, own))) return false;
	}
	for (const [name, progress] of Object.entries(readKeptOwn().progress)) {
		if (progress.changes && !progress.reason && !(await sendProgress(name, progress.changes))) return false;
	}
	return true;
}
const readKeptOwn = (): Kept => readAll()[person.user] ?? { progress: {}, own: {} };

async function sendPlan(name: string, { plan, at }: OwnPlan): Promise<boolean> {
	const { title, about, pace, readings, removed } = plan;
	const answered = await answer(() => call<Plan>("plans.save_plan", { name, title, about, pace, readings, removed }));
	if (answered.kind === "later") return false;
	edit(({ own }) => {
		// Another window can end the session in the meantime.
		if (!own[name]) return;
		const isSame = own[name].at === at;
		if (answered.kind === "ok") own[name] = isSame ? { ...own[name], plan: answered.value, isWaiting: false } : { ...own[name], plan: { ...own[name].plan, modified: answered.value.modified } };
		else if (answered.kind === "refused" && isSame) own[name].reason = answered.reason;
	});
	return true;
}

async function sendProgress(plan: string, changes: Changes): Promise<boolean> {
	const getTicks = (isDone: boolean) => Object.keys(changes.ticks).filter((one) => changes.ticks[one] === isDone);
	const values = { plan, done: getTicks(true).join(" "), undone: getTicks(false).join(" "), on: changes.on, removed: changes.removed };
	const answered = await answer(() => call<Row>("plans.save_progress", values));
	if (answered.kind === "later") return false;
	edit(({ progress }) => {
		const here = progress[plan];
		if (!here) return;
		if (answered.kind === "ok") progress[plan] = settle(here, changes, answered.value);
		else if (answered.kind === "refused") here.reason = answered.reason;
		// The plan is not on the site any more, so a tick means nothing. That the person stopped it still counts.
		else if (answered.kind === "gone") here.changes = here.changes?.removed === undefined ? null : { ticks: {}, removed: here.changes.removed };
	});
	return true;
}

async function call<T>(method: string, values: object): Promise<T> {
	return (await change<{ message: T }>("POST", `method/bibleit.api.${method}`, values)).message;
}

const getTimeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

/** The hour of the email, or null for none. */
export async function saveReminder(hour: number | null): Promise<void> {
	reminder.value = await call<Reminder>("member.save_reminder", { hour, time_zone: getTimeZone() });
}

/** Keep the books of the next readings here. */
async function keepAhead(): Promise<void> {
	const bible = getOwnBible();
	if (!bible) return;
	const steps = running.value.flatMap(({ plan, next }) => (next ? plan!.readings.slice(next.step - 1, next.step - 1 + AHEAD) : []));
	const books = new Set(steps.flatMap((step) => step.split(" ")).map((passage) => passage.split(".")[0]));
	for (const book of bible.books) if (books.has(book.code)) await loadBook(bible, book.code).catch(() => {});
}

/* Guests, and the end of a session */

/** Make what a guest read here a part of the person's account. */
export function addGuestPlans(): void {
	edit((own, all) => {
		const guest = all[GUEST];
		if (!guest) return;
		for (const [name, progress] of Object.entries(guest.progress)) own.progress[name] = join(own.progress[name], progress);
		Object.assign(own.own, guest.own);
		delete all[GUEST];
	});
	syncPlans().catch(console.error);
}

const DECLINED = "bibleit-not-my-plans";
const getNewestGuestTime = () => {
	const { progress, own } = all.value[GUEST] ?? { progress: {}, own: {} };
	return Math.max(0, ...[...Object.values(progress), ...Object.values(own)].map(({ at }) => at));
};
/** Whether to ask about the plans of a guest: once for each person, and again when a guest has read more. */
export function hasNewGuestPlans(): boolean {
	return person.user !== GUEST && getNewestGuestTime() > (readKept<Record<string, number>>(DECLINED)?.[person.user] ?? 0);
}
export function declineGuestPlans(): void {
	keep(DECLINED, { ...readKept<object>(DECLINED), [person.user]: getNewestGuestTime() });
}

/** Delete the copy of the person who signs out. What waits stays until they sign in again. */
export function forgetPlans(): void {
	edit((here, all) => {
		for (const [name, progress] of Object.entries(here.progress)) {
			if (progress.changes) progress.row = null;
			else delete here.progress[name];
		}
		for (const [name, own] of Object.entries(here.own)) if (!own.isWaiting) delete here.own[name];
		if (!Object.keys({ ...here.progress, ...here.own }).length) delete all[person.user];
	});
	const used = Object.entries(all.value).flatMap(([user, one]) => (user === person.user ? [] : Object.keys(one.progress)));
	keepTexts(Object.fromEntries(Object.entries(texts.value).filter(([name]) => used.includes(name))));
	keep(CHOSEN, null);
}
