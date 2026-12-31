// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed, ref, shallowRef, watch } from "vue";

import { ApiError, get, isOffline } from "./api";
import { findBible, getOwnBible } from "./boot";
import { getChapter } from "./bible";
import { countDays, getToday } from "./days";
import { type Group, type Together, addTogether, applyTogether, getGroupPlan, getGroupReading, getPlace, getVersePlace, isGroupKey } from "./group";
import { keepInSync, makeStore } from "./kept";
import { keepChapter, loadBook } from "./library";
import { today } from "./memory";
import { person } from "./person";
import { GUEST } from "./phone";
import { type Changes, EMPTY, type Progress, type Row, change, compare, getDone, getLastDay, isStopped, join, settle, takeRow } from "./progress";
import { type Plan, type Reading, findChapter, getHeard, getNextReading, getOpen, getTick } from "./readings";
import { answer, call, canSend, makeName, makeSync } from "./server";
import { keep, readKept } from "./settings";

// The reading plans and the groups of the person: progress.ts and group.ts with the storage of the browser, the server
// and Vue. The readings of a group are a plan too, with the progress key of the group as its name.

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
	groups: Record<string, Group>;
	/** By the name of the group: how far the leader says that it has read, in the order of the taps. */
	together: Record<string, Together[]>;
}

/** A plan that the site offers, as `plans.get_offered` gives it. */
export type Offered = Pick<Plan, "name" | "title" | "about" | "pace"> & { count: number };

/** What `plans.get_mine` answers. */
interface Mine {
	progress: Row[];
	plans: Plan[];
	/** `modified` of the plans of others that the person follows. */
	followed: Record<string, string>;
	groups: Group[];
	reminder: Reminder | null;
}
interface Reminder {
	hour: number | null;
	time_zone: string | null;
}

const TEXTS = "bibleit-plan-texts";
const OFFERED = "bibleit-offered";
const CHOSEN = "bibleit-chosen-reading";
/** So many readings of each plan are on the phone for a day with no signal. */
const AHEAD = 7;

/* What this device keeps */

const store = makeStore<Kept>(
	"bibleit-plans",
	() => ({ progress: {}, own: {}, groups: {}, together: {} }),
	({ progress, own, together }) => [
		...Object.values(own),
		...Object.values(progress).map((one) => ({ ...one, isWaiting: Boolean(one.changes) })),
		...Object.values(together).flat().map(() => ({ isWaiting: true, reason: "", at: 0 })),
	],
	(kept) => {
		const { progress, own, together } = kept;
		kept.groups = {};
		for (const [name, one] of Object.entries(progress)) {
			if (one.changes) one.row = null;
			else delete progress[name];
		}
		for (const [name, one] of Object.entries(own)) if (!one.isWaiting) delete own[name];
		return Object.keys({ ...progress, ...own, ...together }).length > 0;
	},
);
const { all, own: kept, edit, readOwn } = store;
export const { waitingCount: waitingPlanCount, refusedCount: refusedPlanCount, otherCount: otherPlanCount, hasNewGuest: hasNewGuestPlans, declineGuest: declineGuestPlans } = store;
/** The plans of others that somebody opened here. */
const texts = shallowRef<Record<string, Plan>>(readKept(TEXTS) ?? {});
export const offered = shallowRef<Offered[]>(readKept(OFFERED) ?? []);
/** Plans that are no longer on the site. */
const gone = ref(new Set<string>());

function keepTexts(next: Record<string, Plan>): void {
	texts.value = next;
	keep(TEXTS, next);
}

/* What the screens show */

/** The groups of the person, by name. */
export const groups = computed<Record<string, Group>>(() => {
	const { groups, together } = kept.value;
	return Object.fromEntries(Object.entries(groups).map(([name, group]) => [name, applyTogether(group, together[name] ?? [])]));
});
export const findGroup = (key: string): Group | undefined => Object.values(groups.value).find((group) => group.progress_key === key);
const groupPlans = computed(() => Object.fromEntries(Object.values(groups.value).map((group) => [group.progress_key, getGroupPlan(group)])));

export const getPlan = (name: string): Plan | undefined => kept.value.own[name]?.plan ?? texts.value[name] ?? groupPlans.value[name];
export const isGone = (name: string): boolean => gone.value.has(name) && !getPlan(name);
export const getProgress = (name: string): Progress | undefined => kept.value.progress[name];
const getOwnTicks = (name: string): string[] => getDone(getProgress(name) ?? EMPTY);
/** What the person has read of a plan. What their group read together counts too. */
export function getTicks(name: string): string[] {
	const group = findGroup(name);
	return group ? addTogether(group, groupPlans.value[name], getOwnTicks(name)) : getOwnTicks(name);
}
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
const byLastRead = (a: Running, b: Running) => compare(getProgress(a.name) ?? EMPTY, getProgress(b.name) ?? EMPTY);
/** The plans that the person has not stopped. The one that they read last comes first. */
export const running = computed<Running[]>(() =>
	Object.entries(kept.value.progress)
		.filter(([name, progress]) => !isStopped(progress) && !isGroupKey(name))
		.map(([name]) => {
			const plan = getPlan(name);
			return { name, plan, next: plan ? getNextReading(plan.readings, getOwnTicks(name)) : null };
		})
		.sort(byLastRead),
);
/** The same for each group. */
const groupReadings = computed<Running[]>(() =>
	Object.values(groups.value).map((group) => {
		const name = group.progress_key;
		return { name, plan: groupPlans.value[name], next: getGroupReading(group, getOwnTicks(name), today.value) };
	}),
);
/** Everything that has a next reading. A group in which the person has ticked nothing comes last. */
export const open = computed(() => {
	const isNew = ({ name }: Running) => Number(!getProgress(name));
	return [...running.value, ...groupReadings.value].filter((one) => one.next).sort((a, b) => isNew(a) - isNew(b) || byLastRead(a, b));
});
export const getGroupNext = (group: Group): Reading | null => groupReadings.value.find(({ name }) => name === group.progress_key)?.next ?? null;
export const ownPlans = computed(() => Object.values(kept.value.own).map((own) => own.plan).filter((plan) => !plan.removed));

/** The plans that a guest reads or made here. */
export const guestPlanCount = computed(() => {
	const { progress = {}, own = {} } = all.value[GUEST] ?? {};
	return new Set([...Object.keys(progress), ...Object.keys(own)]).size;
});
/** The email a day, or null on a site that sends none. */
export const reminder = ref<Reminder | null>(null);

/* What the person does */

function changeProgress(name: string, changes: Changes): void {
	edit(({ progress }) => (progress[name] = change(progress[name] ?? EMPTY, changes, Date.now())));
	syncChange();
}

/** What a guest does here goes to no server. */
const syncChange = () => (person.user === GUEST ? keepAhead() : syncPlans());

/** Start a plan, or go on with one that was stopped. */
export function startPlan(name: string, fromBeginning = false): void {
	const done = fromBeginning ? getDone(getProgress(name) ?? EMPTY) : [];
	if (fromBeginning) forgetChoice(name);
	changeProgress(name, { ticks: Object.fromEntries(done.map((tick) => [tick, false])), removed: false });
}

export function stopPlan(name: string): void {
	forgetChoice(name);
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
	syncChange();
	return name;
}

export const hasReadToday = (name: string): boolean => getLastDay(getProgress(name) ?? EMPTY) === getToday();

/** The passage of this day for a person with no plan. Everyone has the same one. */
export function getPassageOfToday(plan: Plan): string {
	return plan.readings[countDays("1970-01-01", getToday()) % plan.readings.length];
}

/* Reading with a plan */

export interface Step {
	plan: string;
	step: number;
}
export interface Current extends Step {
	passage: string;
	tick: string;
	/** The group read it together, and had come to this step before. */
	before?: number;
}

/** The step that the person opened last. It comes before the next readings of all plans. */
export const chosen = ref<Step | null>(readKept(CHOSEN));
/** The step that is read to its end, while its last chapter is still open. */
export const finished = ref<Current | null>(null);

export function choose(plan: string, step: number): void {
	chosen.value = { plan, step };
	finished.value = null;
	keep(CHOSEN, chosen.value);
}

/** Else the chapter of that step would still have its button. */
function forgetChoice(name: string): void {
	if (chosen.value?.plan !== name) return;
	chosen.value = null;
	keep(CHOSEN, null);
}

const getOpenPassages = ({ plan, step }: Step): string[] => {
	return getOpen(getPlan(plan)?.readings ?? [], step, getTicks(plan));
};

/** Open the next reading of a plan. The answer is its first passage. */
export function chooseNext(name: string): string {
	const next = getNextReading(getPlan(name)!.readings, getOwnTicks(name))!;
	choose(name, next.step);
	return next.open[0];
}

/** The reading that this chapter belongs to, when the person has not ticked it yet. */
export function findReading(chapter: string): Current | undefined {
	const steps = open.value.map(({ name, next }) => ({ plan: name, step: next!.step }));
	for (const { plan, step } of chosen.value ? [chosen.value, ...steps] : steps) {
		const passage = findChapter(getOpenPassages({ plan, step }), chapter);
		if (!passage) continue;
		return { plan, step, passage, tick: getTick(getPlan(plan)!.readings, step, passage, getTicks(plan)) };
	}
	return undefined;
}

/** The chapters of a step to hear while this one plays, or none when it is not in the step. */
export const getStepChapters = ({ plan, step }: Step, chapter: string): string[] => getHeard(getPlan(plan)?.readings ?? [], step, getTicks(plan), chapter);

/** Tick a passage. The answer is the next one of the same step, if there is one. */
export function finish(current: Current): string | undefined {
	tick(current.plan, [current.tick], true);
	const [next] = getOpenPassages(current);
	if (next) choose(current.plan, current.step);
	else finished.value = current;
	return next;
}

export function undoFinish(): void {
	const { plan, step, tick: last, before } = finished.value!;
	const group = findGroup(plan);
	if (before === undefined) tick(plan, [last], false);
	else if (group) saveTogether(group, before, step);
	choose(plan, step);
}

/* Reading in a group */

/** Whether a leader can say that the group has read this together: its last passage, and no reading that is still to come. */
export function canFinishTogether({ plan, step }: Current): boolean {
	const group = findGroup(plan);
	const isNow = group && step > group.read_together && step <= getPlace(group, today.value);
	return Boolean(isNow && group.is_leader && getOpenPassages({ plan, step }).length === 1);
}

export function finishTogether(current: Current): void {
	const group = findGroup(current.plan)!;
	saveTogether(group, current.step);
	finished.value = { ...current, before: group.read_together };
}

/** The group has come to this step, or goes back to it from the step *insteadOf*. */
export function saveTogether({ name, progress_key }: Group, step: number, insteadOf?: number): void {
	const change: Together = insteadOf === undefined ? { progress_key, step, on: getToday() } : { progress_key, step, instead_of: insteadOf };
	edit(({ together }) => (together[name] = [...(together[name] ?? []), change]));
	syncPlans();
}

/** Keep what the server says of a group. Null: the person is not in it any more. */
export function takeGroup(name: string, group: Group | null): void {
	edit((here) => {
		if (group) here.groups[name] = group;
		else forgetGroup(here, name);
	});
	syncPlans();
}

function forgetGroup(here: Kept, name: string): void {
	delete here.progress[here.groups[name]?.progress_key];
	delete here.groups[name];
	delete here.together[name];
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
	store.start();
	keepInSync(syncPlans);
	watch(() => getOwnBible()?.name, keepAhead);
}

/** Send what waits, then take what changed elsewhere. */
export const syncPlans = makeSync("bibleit-plans", run);

async function run(): Promise<void> {
	if (isOffline.value) return;
	if (person.user === GUEST) await loadTexts(running.value.map(({ name }) => name));
	else if (await canSend()) await exchange();
	keepAhead();
}

/** Whether this page knows all groups of the person. */
export const hasGroups = ref(false);

async function exchange(): Promise<void> {
	if (!(await sendAll())) return;
	const before = JSON.stringify(readOwn().groups);
	const mine = await answer(() => get<Mine>("plans.get_mine"));
	// A group that changed in the meantime is perhaps older in this answer. The next run is on its way.
	if (mine.kind !== "ok" || JSON.stringify(readOwn().groups) !== before) return;

	takeMine(mine.value);
	hasGroups.value = true;
	await sendAll();
	const { progress, followed } = mine.value;
	// Not a plan that was started after the server answered.
	for (const { plan, removed } of progress) if (!removed && !isOwn(plan) && !isGroupKey(plan) && !(plan in followed)) forgetText(plan);
	await loadTexts(Object.keys(followed).filter((name) => texts.value[name]?.modified !== followed[name]));

	reminder.value = mine.value.reminder;
	const { hour, time_zone } = mine.value.reminder ?? {};
	if (hour != null && time_zone !== getTimeZone()) await saveReminder(hour);
}

async function loadTexts(names: string[]): Promise<void> {
	for (const name of names) await answer(() => loadPlan(name));
}

function takeMine({ progress, plans, groups }: Mine): void {
	edit((here) => {
		here.groups = Object.fromEntries(groups.map((group) => [group.name, group]));
		for (const name of Object.keys(here.together)) if (!here.groups[name]) delete here.together[name];
		const rows = new Map(progress.map((row) => [row.plan, row]));
		for (const name of new Set([...rows.keys(), ...Object.keys(here.progress)])) {
			const known = here.progress[name] ?? EMPTY;
			const row = rows.get(name) ?? null;
			// Whoever left a group and joined it again begins without ticks, also on this device.
			here.progress[name] = takeRow(isGroupKey(name) && !row ? { ...known, row } : known, row);
		}
		// Ticks of a list that a group has no more, or of a group that the person has left.
		const keys = groups.map((group) => group.progress_key);
		for (const [name, { row, changes }] of Object.entries(here.progress)) {
			if (isGroupKey(name) && (!keys.includes(name) || !(row || changes))) delete here.progress[name];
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
	for (const [name, own] of Object.entries(readOwn().own)) {
		if (own.isWaiting && !own.reason && !(await sendPlan(name, own))) return false;
	}
	const { own, progress } = readOwn();
	for (const [name, { changes, reason }] of Object.entries(progress)) {
		// The server knows no ticks of a plan that it has refused, and would call the plan gone.
		if (changes && !reason && !own[name]?.isWaiting && !(await sendProgress(name, changes))) return false;
	}
	for (const [name, waiting] of Object.entries(readOwn().together)) {
		for (const one of waiting) {
			const kind = await sendTogether(name, one);
			if (kind === "later") return false;
			// The next one builds on it.
			if (kind === "held") break;
		}
	}
	return true;
}

async function sendTogether(group: string, change: Together): Promise<string> {
	const answered = await answer(() => call<Group>("groups.save_together", { group, ...change }));
	if (["later", "held"].includes(answered.kind)) return answered.kind;
	edit((here) => {
		// Refused or gone: the person leads it no more, and the next answer of the server shows how it is.
		here.together[group]?.shift();
		if (!here.together[group]?.length) delete here.together[group];
		if (answered.kind === "ok" && here.groups[group]) here.groups[group] = answered.value;
	});
	return answered.kind;
}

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
	if (answered.kind === "gone" && !isGroupKey(plan)) forgetText(plan);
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

const getTimeZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone;

/** The hour of the email, or null for none. */
export async function saveReminder(hour: number | null): Promise<void> {
	reminder.value = await call<Reminder>("member.save_reminder", { hour, time_zone: getTimeZone() });
}

/** Keep the books of the next readings here. A slow download does not hold up what is sent. */
export const keepAhead = makeSync("bibleit-plans-ahead", async () => {
	const bible = getOwnBible();
	if (!bible || isOffline.value) return;
	const steps = open.value.flatMap(({ plan, next }) => plan!.readings.slice(next!.step - 1, next!.step - 1 + AHEAD));
	const books = new Set(steps.flatMap((step) => step.split(" ")).map((passage) => passage.split(".")[0]));
	for (const book of bible.books) if (books.has(book.code)) await loadBook(bible, book.code).catch(() => {});

	for (const { verses } of Object.values(groups.value)) {
		const verse = verses[getVersePlace(verses, today.value)];
		const own = verse && findBible(verse.bible);
		if (own) await keepChapter(own, getChapter(verse.passage)).catch(() => {});
	}
});

/* Guests, and the end of a session */

/** Make what a guest read here a part of the person's account. */
export function addGuestPlans(): void {
	edit((own, all) => {
		const guest = all[GUEST];
		if (!guest) return;
		for (const [name, progress] of Object.entries(guest.progress)) {
			// The person's account is perhaps not here yet, and can have the plan that the guest stopped.
			if (own.progress[name] || !isStopped(progress)) own.progress[name] = join(own.progress[name] ?? EMPTY, progress);
		}
		Object.assign(own.own, guest.own);
		delete all[GUEST];
	});
	syncPlans();
}

/** Delete the copy of the person who signs out. What waits stays until they sign in again. */
export function forgetPlans(): void {
	store.forget();
	const used = Object.entries(all.value).flatMap(([user, one]) => (user === person.user ? [] : Object.keys(one.progress)));
	keepTexts(Object.fromEntries(Object.entries(texts.value).filter(([name]) => used.includes(name))));
	keep(CHOSEN, null);
}
