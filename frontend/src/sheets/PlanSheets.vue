<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="startplan" :title="__('Start a plan')">
		<Row v-for="plan in own" :key="plan.name" :label="plan.title" :about="plan.about" :value="getState(plan.name)" @click="open(plan.name)" />
		<Row v-for="plan in offered" :key="plan.name" :label="getTitle(plan)" :about="getAbout(plan)" :value="getState(plan.name)" @click="open(plan.name)" />
		<p v-if="!offered.length" class="py-2 text-p-lg text-ink-gray-7" role="status">{{ isOffline ? __("The list of plans needs a signal.") : __("This site offers no plans.") }}</p>
		<Button size="lg" variant="subtle" class="big mt-4 w-full" icon-left="lucide-plus" :label="__('Make a plan')" @click="openSheet('makeplan', { name: '' })" />
	</FormSheet>

	<FormSheet name="makeplan" typing :title="edited ? __('Change the plan') : __('Make a plan')">
		<form v-if="bible" id="make-plan" class="grid gap-4" @submit.prevent="save()">
			<TextInput v-model="title" size="lg" class="tall" :label="__('Title')" :placeholder="isWritten ? '' : books || __('Paul’s letters')" maxlength="140" autocomplete="off" />
			<template v-if="isWritten">
				<Textarea v-model="lines" size="lg" :rows="8" class="readings-box" :label="__('Readings')" :description="__('One reading on each line, such as Genesis 1; Matthew 1')" spellcheck="false" />
			</template>
			<template v-else>
				<TextInput v-model="books" size="lg" class="tall" :label="__('Books')" :placeholder="__('Romans to Philemon')" autocomplete="off" />
				<div>
					<p id="chapters-at-a-time" class="text-base text-ink-gray-7">{{ __("Chapters at a time") }}</p>
					<div class="mt-1.5 flex flex-wrap gap-2" role="group" aria-labelledby="chapters-at-a-time">
						<button v-for="number in 5" :key="number" type="button" class="flex size-11 items-center justify-center rounded-full text-lg" :class="count === number ? 'bg-surface-gray-10 text-ink-base' : 'bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3'" :aria-pressed="count === number" @click="count = number">{{ number }}</button>
					</div>
				</div>
			</template>
			<TabButtons v-model="pace" class="segments w-full" size="md" fluid :options="paces" :aria-label="__('Pace')" />
		</form>
		<button v-if="!edited && !isWritten" type="button" class="link text-lg text-ink-gray-8" @click="writeIt()">{{ __("Write the readings yourself") }}</button>
		<template #actions>
			<!-- Beside the button, because the keys of a phone cover the end of the sheet. -->
			<p class="mb-2.5 max-h-24 overflow-y-auto text-p-base empty:hidden" :class="fault ? 'text-ink-red-7' : 'text-ink-gray-7'" role="status">{{ fault || summary }}</p>
			<Button type="submit" form="make-plan" size="lg" variant="solid" class="big w-full" :label="edited ? __('Save') : __('Start')" :disabled="Boolean(fault) || !readings.length || !finalTitle" />
		</template>
	</FormSheet>

	<FormSheet name="goon" :title="plan ? getTitle(plan) : ''">
		<p class="text-p-lg text-ink-gray-8">{{ __("Go on, or from the beginning?") }}</p>
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('From the beginning')" @click="goOn(true)" />
				<Button size="lg" variant="solid" class="big" :label="__('Go on')" @click="goOn(false)" />
			</div>
		</template>
	</FormSheet>

	<FormSheet name="shareplan" :title="__('Share')">
		<template v-if="plan">
			<template v-if="isOnlyHere(plan.name)">
				<p class="text-p-lg text-ink-gray-8">{{ getReason(plan.name) ? __("Not saved on the server: {0}", [getReason(plan.name)]) : onlyHere }}</p>
				<Button v-if="isGuest" size="lg" variant="solid" class="big mt-4 px-5" :label="__('Sign in')" @click="openSheet('signin')" />
			</template>
			<template v-else>
				<Qr class="mx-auto max-w-60" :text="address" :label="getTitle(plan)" />
				<p class="mt-4 break-all text-center text-p-base text-ink-gray-7">{{ address }}</p>
				<p class="mt-1 text-center text-p-base text-ink-gray-7">{{ __("Whoever has this address can open the plan. They do not see what you have read.") }}</p>
			</template>
		</template>
		<template v-if="plan && !isOnlyHere(plan.name)" #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Copy')" @click="copy(address)" />
				<Button size="lg" variant="solid" class="big" :label="__('Share')" @click="share(`${getTitle(plan)}\n${address}`)" />
			</div>
		</template>
	</FormSheet>

	<FormSheet name="reminder" :title="__('Reminder')">
		<p class="text-p-lg text-ink-gray-8">{{ __("One email a day while you follow a plan or read in a group, unless you have read that day. It does not say what you read.") }}</p>
		<label class="mt-4 block text-base text-ink-gray-7" for="reminder-hour">{{ __("Send it at") }}</label>
		<select id="reminder-hour" v-model="hour" class="mt-1.5 min-h-12 w-full rounded-5 border-0 bg-surface-gray-2 px-3.5 text-lg text-ink-gray-9">
			<option :value="null">{{ __("Off") }}</option>
			<option v-for="(_one, place) in 24" :key="place" :value="place">{{ getHour(place) }}</option>
		</select>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions>
			<Button size="lg" variant="solid" class="big w-full" :label="__('Save')" :loading="isBusy" @click="saveHour()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, ErrorMessage, TabButtons, TextInput, Textarea, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { ApiError, isOffline } from "@/data/api";
import { getOwnBible } from "@/data/boot";
import { isGuest } from "@/data/notes";
import { chooseNext, getPlan, getProgress, getReason, isOnlyHere, loadOffered, offered, ownPlans, reminder, running, savePlan, saveReminder, startPlan } from "@/data/plans";
import { LONGEST_READINGS, MOST_PASSAGES, MOST_STEPS, getName, getPassages, makeReadings, readBooks, readLines, writeLines } from "@/data/readings";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import Qr from "@/parts/Qr.vue";
import Row from "@/parts/Row.vue";
import { getAbout, getHour, getPlanAddress, getTitle } from "@/plan";
import { getOwnAddress } from "@/read";
import { copy, share } from "@/share";
import { closeSheet, isPhone, openSheet, sheet } from "@/ui";

const router = useRouter();
const bible = computed(getOwnBible);
/** The plan that the open sheet is about. */
const plan = computed(() => (sheet.name ? getPlan(sheet.name) : undefined));

/* Start a plan */
const own = computed(() => ownPlans.value.filter(({ name }) => !offered.value.some((one) => one.name === name)));
function getState(name: string): string {
	return running.value.some((one) => one.name === name && one.next) ? __("Started") : "";
}
function open(name: string): void {
	closeSheet();
	router.push(`/plan/${name}`);
}
function goOn(fromBeginning: boolean): void {
	startPlan(sheet.name, fromBeginning);
	closeSheet();
	router.push(getOwnAddress(chooseNext(sheet.name)));
}

/* Make a plan */
const title = ref("");
const books = ref("");
const count = ref(1);
const pace = ref<"Day" | "Week">("Day");
const isWritten = ref(false);
const lines = ref("");
const edited = computed(() => (sheet.open === "makeplan" ? plan.value : undefined));
const paces = computed(() => [
	{ label: __("Each day"), value: "Day" },
	{ label: __("Each week"), value: "Week" },
]);

watch(
	() => sheet.open,
	(name) => {
		if (name === "startplan") loadOffered().catch(() => {});
		if (name === "reminder") hour.value = reminder.value?.hour ?? null;
		if (name !== "makeplan") return;
		title.value = edited.value?.title ?? "";
		pace.value = edited.value?.pace ?? "Day";
		lines.value = edited.value && bible.value ? writeLines(edited.value.readings, bible.value) : "";
		isWritten.value = Boolean(edited.value);
		books.value = "";
		count.value = 1;
	},
);

/** The word between two books, as in "Romans to Philemon". */
const typedBooks = computed(() => readBooks(books.value, bible.value!, __("to")));
const written = computed(() => readLines(lines.value, bible.value!));
const readings = computed(() => {
	if (!bible.value || sheet.open !== "makeplan") return [];
	return isWritten.value ? written.value.readings : makeReadings(bible.value, typedBooks.value.books, count.value);
});
const finalTitle = computed(() => title.value.trim() || (isWritten.value ? "" : books.value.trim().slice(0, 140)));

const fault = computed(() => {
	if (!bible.value || sheet.open !== "makeplan") return "";
	if (!isWritten.value) return typedBooks.value.unread.length ? __("No such book: {0}", [typedBooks.value.unread.join(", ")]) : "";
	const [line] = written.value.unread;
	if (line) return __("Line {0} cannot be read: {1}", [line, lines.value.split("\n")[line - 1].trim() || __("it is empty")]);
	const { length } = readings.value;
	if (length > MOST_STEPS || readings.value.join("\n").length > LONGEST_READINGS) return __("This plan is too long. A plan can have {0} readings.", [MOST_STEPS]);
	const full = readings.value.findIndex((_reading, place) => getPassages(readings.value, place + 1).length > MOST_PASSAGES);
	if (full >= 0) return __("Line {0} has too many passages. {1} are the most.", [full + 1, MOST_PASSAGES]);
	const isShorter = edited.value && getProgress(edited.value.name) && length < edited.value.readings.length;
	if (isShorter) return __("You have started this plan, so no reading can go. Change one, or add more at the end.");
	return length && !finalTitle.value ? __("Please type a title.") : "";
});
const summary = computed(() => {
	const { length } = readings.value;
	if (!length) return isWritten.value ? "" : __("The readings show here.");
	const [first, last] = [readings.value[0], readings.value[length - 1]].map((reading) => reading.split(" ").map((passage) => getName(bible.value!, passage)).join(", "));
	if (length === 1) return pace.value === "Week" ? __("1 week: {0}", [first]) : __("1 day: {0}", [first]);
	return pace.value === "Week" ? __("{0} weeks, from {1} to {2}", [length, first, last]) : __("{0} days, from {1} to {2}", [length, first, last]);
});

function writeIt(): void {
	lines.value = writeLines(readings.value, bible.value!);
	title.value = finalTitle.value;
	isWritten.value = true;
}
function getAboutText(): string {
	if (isWritten.value) return edited.value?.about ?? "";
	if (pace.value === "Week") return count.value === 1 ? __("One chapter a week") : __("{0} chapters a week", [count.value]);
	return count.value === 1 ? __("One chapter a day") : __("{0} chapters a day", [count.value]);
}
function save(): void {
	if (fault.value || !readings.value.length || !finalTitle.value) return;
	const values = { title: finalTitle.value, about: getAboutText(), pace: pace.value, readings: readings.value };
	const name = savePlan(values, edited.value?.name);
	if (!edited.value) startPlan(name);
	open(name);
}

/* Share */
const address = computed(() => getPlanAddress(sheet.name));
const onlyHere = computed(() => {
	if (!isGuest.value) return __("This plan is not on the server yet. It goes there when there is a signal.");
	return isPhone.value ? __("This plan is only on this phone. Sign in first to share it.") : __("This plan is only on this device. Sign in first to share it.");
});

/* Reminder */
const hour = ref<number | null>(null);
const error = ref("");
const isBusy = ref(false);
async function saveHour(): Promise<void> {
	isBusy.value = true;
	error.value = "";
	try {
		await saveReminder(hour.value);
		closeSheet();
		toast.success(hour.value === null ? __("The reminder is off") : __("The email comes at {0}", [getHour(hour.value)]));
	} catch (failure) {
		error.value = failure instanceof ApiError && failure.isNoAnswer ? __("This needs a signal.") : __("Something went wrong. Please try again.");
	}
	isBusy.value = false;
}
</script>
