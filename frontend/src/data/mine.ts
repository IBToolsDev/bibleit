// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed } from "vue";

import * as notes from "./notes";
import * as plans from "./plans";

// Everything that belongs to the person: notes, highlights and plans.

/** Changes that wait for a signal. */
export const waitingCount = computed(() => notes.waitingCount.value + plans.waitingPlanCount.value);
/** What another person left here when they signed out. It waits until they sign in. */
export const otherCount = computed(() => notes.otherCount.value + plans.otherPlanCount.value);
/** What is on no server: what a guest has here, and what still waits. */
export const onlyHereCount = computed(() => {
	const guest = notes.guestCount.value + plans.guestPlanCount.value;
	const waiting = notes.isGuest.value ? 0 : notes.marks.value.filter((mark) => mark.isWaiting).length + plans.waitingPlanCount.value;
	return guest + waiting + otherCount.value;
});

/** Show everything, and keep it right from now on. The answer is whether to ask about what a guest has here. */
export async function startMine(): Promise<boolean> {
	await notes.startNotes();
	plans.startPlans();
	return (await notes.hasNewGuestMarks()) || plans.hasNewGuestPlans();
}

/** Make what a guest has here a part of the person's account. */
export async function addGuest(): Promise<void> {
	plans.addGuestPlans();
	await notes.addGuestMarks();
}

export async function declineGuest(): Promise<void> {
	plans.declineGuestPlans();
	await notes.declineGuestMarks();
}

/** Delete the copy of the person who signs out. What waits stays until they sign in again. */
export async function forgetMine(): Promise<void> {
	await notes.forgetNotes();
	plans.forgetPlans();
}
