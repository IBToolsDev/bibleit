// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed } from "vue";

import * as memory from "./memory";
import * as notes from "./notes";
import * as plans from "./plans";
import { forgetReading } from "./player";

// Everything that belongs to the person: notes and highlights, plans, and memory verses.

/** Changes that wait for a signal. */
export const waitingCount = computed(() => notes.waitingCount.value + plans.waitingPlanCount.value + memory.waitingVerseCount.value);
/** What the server refused, so that it waits for the person. */
export const refusedCount = computed(() => notes.marks.value.filter((mark) => mark.reason).length + plans.refusedPlanCount.value + memory.refusedVerseCount.value);
/** What another person left here when they signed out. It waits until they sign in. */
export const otherCount = computed(() => notes.otherCount.value + plans.otherPlanCount.value + memory.otherVerseCount.value);
/** What is on no server: what a guest has here, and what still waits. */
export const onlyHereCount = computed(() => {
	const guest = notes.guestCount.value + plans.guestPlanCount.value + memory.guestVerseCount.value;
	return guest + (notes.isGuest.value ? 0 : waitingCount.value + refusedCount.value) + otherCount.value;
});

/** Get the words of the next readings and of the memory verses again, after somebody deleted a Bible here. */
export function keepWords(): void {
	plans.keepAhead();
	memory.keepVerses();
}

/** Show everything, and keep it right from now on. The answer is whether to ask about what a guest has here. */
export async function startMine(): Promise<boolean> {
	await notes.startNotes();
	plans.startPlans();
	memory.startVerses();
	return (await notes.hasNewGuestMarks()) || plans.hasNewGuestPlans() || memory.hasNewGuestVerses();
}

/** Make what a guest has here a part of the person's account. */
export async function addGuest(): Promise<void> {
	plans.addGuestPlans();
	memory.addGuestVerses();
	await notes.addGuestMarks();
}

export async function declineGuest(): Promise<void> {
	plans.declineGuestPlans();
	memory.declineGuestVerses();
	await notes.declineGuestMarks();
}

/** Delete the copy of the person who signs out. What waits stays until they sign in again. */
export async function forgetMine(): Promise<void> {
	await notes.forgetNotes();
	plans.forgetPlans();
	memory.forgetVerses();
	forgetReading();
}
