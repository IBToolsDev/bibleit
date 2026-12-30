<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="groupreading" :title="__('Reading')">
		<Row icon="lucide-plus" :label="__('Your own readings')" @click="openSheet('reading', { part: 'new' })" />
		<h3 class="mt-2 text-base text-ink-gray-7">{{ __("Plans") }}</h3>
		<Row v-for="plan in plans" :key="plan.name" :label="getTitle(plan)" :about="getAbout(plan)" @click="openSheet('groupplan', { part: plan.name })" />
		<p v-if="!plans.length" class="py-2 text-p-lg text-ink-gray-7" role="status">{{ isOffline ? __("The list of plans needs a signal.") : __("This site offers no plans.") }}</p>
	</FormSheet>

	<FormSheet name="groupplan" :title="plan ? getTitle(plan) : __('Plan')">
		<TextInput v-model="day" type="date" size="lg" class="tall" :label="__('First day')" :description="day && getLongDay(day)" />
		<p v-if="group?.readings.length" class="mt-4 text-p-lg text-ink-gray-8">{{ REPLACES }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions><Button size="lg" variant="solid" class="big w-full" :label="__('Start')" :disabled="!day || !plan" :loading="isBusy" @click="startPlan()" /></template>
	</FormSheet>

	<FormSheet name="reading" typing :title="step ? __('Change the reading') : days.length ? __('Next reading') : __('First reading')">
		<form id="group-reading" class="grid gap-4" @submit.prevent="saveReading()">
			<TextInput v-model="typed" size="lg" class="tall" :label="__('Passage')" :placeholder="__('Mark 4-6; Psalm 4')" autocomplete="off" enterkeyhint="next" />
			<TextInput v-model="day" type="date" size="lg" class="tall" :label="__('Day')" :description="day && getLongDay(day)" />
		</form>
		<p v-if="isNew && group?.readings.length" class="mt-4 text-p-lg text-ink-gray-8">{{ REPLACES }}</p>
		<Switch v-if="step && step < days.length" v-model="isAll" class="switch-row mt-3" size="md" :label="__('Move all later days too')" />
		<template #actions>
			<!-- Beside the button, because the keys of a phone cover the end of the sheet. -->
			<p class="mb-2.5 text-p-base text-ink-red-7 empty:hidden" role="status">{{ readingFault || error }}</p>
			<Button type="submit" form="group-reading" size="lg" variant="solid" class="big w-full" :label="__('Save')" :disabled="!reading || !day || Boolean(readingFault)" :loading="isBusy" />
		</template>
	</FormSheet>

	<FormSheet name="readings" :title="__('All readings')">
		<ErrorMessage class="mb-2" :message="error" />
		<button v-if="first" type="button" class="link text-lg text-ink-gray-8" @click="showBefore()">{{ __("Show the readings before") }}</button>
		<Row v-for="one in shownReadings" :key="one" :label="getStepNames(group!, one)" :value="getShortDay(days[one - 1])" @click="openSheet('reading', { part: `${one}` })" />
		<Button v-if="first + limit < days.length" size="lg" class="big mt-2 w-full" :label="__('More')" @click="limit += PAGE" />
		<div class="mt-3 border-t border-outline-gray-1 pt-2">
			<Row icon="lucide-plus" :label="__('Next reading')" @click="openSheet('reading', { part: '' })" />
			<Row icon="lucide-list-checks" :label="__('Another plan')" @click="openSheet('groupreading')" />
			<Row v-if="group?.read_together" icon="lucide-calendar-days" :label="__('Go by the days again')" :about="__('Then the group no longer waits for “We read it together”.')" @click="act(() => goByDays(group!).then(closeSheet))" />
		</div>
	</FormSheet>

	<FormSheet name="groupverses" :title="__('All verses')">
		<ErrorMessage class="mb-2" :message="error" />
		<Row v-for="(verse, place) in group?.verses" :key="place" :label="getVerseName(verse)" :aside="getVerseBible(verse)?.short_title" :value="getShortDay(verse.learn_by)" @click="openSheet('groupverse', { part: `${place + 1}` })" />
		<template #actions><Button size="lg" variant="subtle" class="big w-full" icon-left="lucide-plus" :label="__('Add verses')" @click="openSheet('addverses')" /></template>
	</FormSheet>

	<FormSheet name="groupverse" :title="edited ? getVerseName(edited) : ''">
		<TextInput v-model="day" type="date" size="lg" class="tall" :label="__('Day')" :description="day && getLongDay(day)" />
		<Switch v-if="step < (group?.verses.length ?? 0)" v-model="isAll" class="switch-row mt-3" size="md" :label="__('Move all later days too')" />
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Remove')" :disabled="isBusy" @click="save({ verses: group!.verses.filter((_verse, place) => place !== step - 1) }, 'groupverses')" />
				<Button size="lg" variant="solid" class="big" :label="__('Save')" :disabled="!day" :loading="isBusy" @click="moveVerse()" />
			</div>
		</template>
	</FormSheet>

	<FormSheet name="addverses" typing :title="__('Memory verse')">
		<Textarea v-model="lines" size="lg" :rows="4" :label="__('One verse on each line')" :placeholder="__('John 3:16')" spellcheck="false" />
		<TextInput v-model="day" type="date" size="lg" class="tall mt-4" :label="__('Day')" :description="day && getLongDay(day)" />
		<p v-if="added.length > 1" class="mt-3 text-p-base text-ink-gray-7">{{ __("Each next verse is a week later, so the last one is for {0}.", [getLongDay(added[added.length - 1].learn_by)]) }}</p>
		<template #actions>
			<p class="mb-2.5 text-p-base text-ink-red-7 empty:hidden" role="status">{{ unread ? __("No such verse: {0}. It has to be in one chapter.", [unread]) : error }}</p>
			<Button size="lg" variant="solid" class="big w-full" :label="__('Save')" :disabled="!added.length || Boolean(unread) || !day" :loading="isBusy" @click="addVerses()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, ErrorMessage, Switch, TextInput, Textarea } from "frappe-ui";
import { computed, nextTick, ref, watch } from "vue";

import { isOffline } from "@/data/api";
import { getOwnBible } from "@/data/boot";
import { addDays } from "@/data/days";
import { type GroupVerse, dateReadings, getDay, getNextDay, getPlace, isInOrder, moveDay } from "@/data/group";
import { type GroupValues, goByDays, saveGroup } from "@/data/groups";
import { loadWords } from "@/data/library";
import { today } from "@/data/memory";
import { getPlan, loadOffered, loadPlan, offered, ownPlans } from "@/data/plans";
import { findVerses, readLines, writeLines } from "@/data/readings";
import { __ } from "@/data/translate";
import { getLongDay, getShortDay, getStepNames, getVerseBible, getVerseName, isConflict, useAct, useSheetGroup } from "@/group";
import FormSheet from "@/parts/FormSheet.vue";
import Row from "@/parts/Row.vue";
import { getAbout, getTitle } from "@/plan";
import { type SheetName, closeSheet, openSheet, sheet } from "@/ui";

const PAGE = 30;
const REPLACES = __("It takes the place of the readings that are there, and what everyone has read of those goes.");

const { group, follow } = useSheetGroup();
const { isBusy, error, act } = useAct();

const save = (values: GroupValues, list?: SheetName) => act(() => send(values, list));

/** When another leader was faster, an open reading or verse is perhaps another one now, so its *list* opens. What is new
 * can come after the change of the other one. */
async function send(values: GroupValues, list?: SheetName): Promise<void> {
	try {
		await saveGroup(group.value!, values);
		closeSheet();
	} catch (failure) {
		if (isConflict(failure)) {
			if (list) openSheet(list);
			else follow();
			await nextTick();
		}
		throw failure;
	}
}

/** The first of the group's own readings, in the place of all that are there. */
const isNew = computed(() => sheet.open === "reading" && sheet.part === "new");
const days = computed(() => (isNew.value ? [] : (group.value?.readings.map(getDay) ?? [])));
/** The number of the open reading or verse. A new reading has 0. */
const step = ref(0);
const day = ref("");
const isAll = ref(true);

watch(
	() => [sheet.open, sheet.part],
	([name]) => {
		if (name === "groupreading") loadOffered().catch(() => {});
		if (name === "groupplan") {
			day.value = today.value;
			if (!plan.value) act(() => loadPlan(sheet.part));
		}
		if (name === "readings") openReadings();
		if (name === "reading") openReading();
		if (name === "groupverse") {
			step.value = Number(sheet.part);
			day.value = edited.value?.learn_by ?? "";
			isAll.value = true;
		}
		if (name === "addverses") {
			lines.value = "";
			day.value = getNextDay(group.value?.verses.map((verse) => verse.learn_by) ?? [], today.value);
		}
	},
);

/* A plan */
const plans = computed(() => [...ownPlans.value, ...offered.value.filter(({ name }) => !ownPlans.value.some((own) => own.name === name))]);
const plan = computed(() => (sheet.open === "groupplan" ? getPlan(sheet.part) : undefined));
const startPlan = () => save({ readings: dateReadings(plan.value!.readings, plan.value!.pace, day.value), is_new_list: true });

/* All readings, from the one before now */
const first = ref(0);
const limit = ref(PAGE);
const shownReadings = computed(() => days.value.map((_day, place) => place + 1).slice(first.value, first.value + limit.value));
function openReadings(): void {
	first.value = Math.max(0, Math.min(getPlace(group.value!, today.value), days.value.length) - 3);
	limit.value = PAGE;
}
function showBefore(): void {
	const count = Math.min(first.value, PAGE);
	first.value -= count;
	limit.value += count;
}

/* One reading */
const typed = ref("");
function openReading(): void {
	step.value = isNew.value ? 0 : Number(sheet.part);
	const line = group.value!.readings[step.value - 1];
	typed.value = line ? writeLines([line.slice(11)], getOwnBible()!) : "";
	day.value = line ? getDay(line) : getNextDay(days.value, today.value);
	isAll.value = true;
}
const reading = computed(() => {
	const read = readLines(typed.value, getOwnBible()!);
	return read.unread.length ? "" : (read.readings[0] ?? "");
});
const newDays = computed(() => (step.value ? moveDay(days.value, step.value - 1, day.value || days.value[step.value - 1], isAll.value) : [...days.value, day.value]));
const readingFault = computed(() => {
	if (sheet.open !== "reading") return "";
	if (typed.value.trim() && !reading.value) return __("No such passage. Put a semicolon between two.");
	if (!day.value || isInOrder(newDays.value)) return "";
	const place = (step.value || newDays.value.length) - 1;
	return day.value < days.value[place - 1] ? __("The reading before this one is for {0}.", [getLongDay(days.value[place - 1])]) : __("The reading after this one is for {0}.", [getLongDay(days.value[place + 1])]);
});
function saveReading(): void {
	if (!reading.value || !day.value || readingFault.value) return;
	const own = (step.value || newDays.value.length) - 1;
	const readings = newDays.value.map((one, place) => `${one} ${place === own ? reading.value : group.value!.readings[place].slice(11)}`);
	save({ readings, is_new_list: isNew.value }, step.value ? "readings" : undefined);
}

/* The verses */
const edited = computed(() => group.value?.verses[step.value - 1]);
const lines = ref("");
const typedVerses = computed(() => lines.value.split("\n").map((line) => line.trim()).filter(Boolean));
const unread = computed(() => typedVerses.value.find((line) => findVerses(line, getOwnBible()!).length !== 1) ?? "");
const added = computed<GroupVerse[]>(() => {
	if (unread.value || !day.value) return [];
	const { name } = getOwnBible()!;
	return typedVerses.value.map((line, place) => ({ passage: findVerses(line, getOwnBible()!)[0], bible: name, learn_by: addDays(day.value, place * 7) }));
});
/** Nobody can learn a verse that this Bible does not have. */
const addVerses = () =>
	act(async () => {
		const [bible, verses, typed] = [getOwnBible()!, added.value, typedVerses.value];
		const words = await loadWords(bible, verses.map((verse) => verse.passage));
		const missing = verses.findIndex((verse) => words[verse.passage] === "");
		if (missing >= 0) return void (error.value = __("The {0} does not have this verse: {1}.", [bible.short_title, typed[missing]]));
		await send({ verses: [...group.value!.verses, ...verses] });
	});
function moveVerse(): void {
	const { verses } = group.value!;
	const moved = moveDay(verses.map((verse) => verse.learn_by), step.value - 1, day.value, isAll.value);
	save({ verses: verses.map((verse, place) => ({ ...verse, learn_by: moved[place] })) }, "groupverses");
}
</script>
