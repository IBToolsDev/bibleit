<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="__('Plan')" back="/today" />
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10 print:hidden">
		<div v-if="!plan" class="py-12 text-center" role="status">
			<Drawing :name="isGone(name) ? 'signpost' : 'cloud'" />
			<p class="mt-5 text-xl-semibold text-ink-gray-9">{{ isGone(name) ? __("This plan is no longer here") : failed ? __("This plan needs a signal") : __("Waiting for the signal") }}</p>
			<Button v-if="isGone(name)" size="lg" variant="subtle" class="big mt-4 px-5" :label="__('Start a plan')" @click="openSheet('startplan')" />
			<Button v-else-if="failed" size="lg" variant="outline" class="big mt-4 px-5" :label="__('Try again')" @click="load()" />
		</div>
		<template v-else>
			<h2 class="quote text-balance break-words text-[2rem] leading-tight text-ink-gray-9"><bdi>{{ getTitle(plan) }}</bdi></h2>
			<p class="mt-2 break-words text-p-lg text-ink-gray-6"><bdi>{{ getAbout(plan) }}</bdi></p>
			<p v-if="getReason(name)" class="mt-3 text-p-base text-ink-red-7" role="status">{{ __("Not saved on the server: {0}", [getReason(name)]) }}</p>

			<p v-if="isFinished" class="mt-5 text-p-xl text-ink-gray-9">{{ __("You have read all of {0}.", [getTitle(plan)]) }}</p>
			<p v-else-if="isRunning" class="mt-5 text-p-xl text-ink-gray-9">{{ __("Next: {0}", [getName(next!.open[0])]) }}</p>
			<div class="mt-5 flex flex-wrap gap-2.5">
				<Button v-if="isFinished" size="lg" variant="solid" class="big px-6" :label="__('Read it again')" @click="begin()" />
				<Button v-else size="lg" variant="solid" class="big px-6" :label="isRunning ? __('Read') : __('Start')" @click="start()" />
				<Button size="lg" variant="subtle" class="big px-5" icon-left="lucide-share" :label="__('Share')" @click="openSheet('shareplan', { name })" />
				<Button size="lg" variant="subtle" class="big px-5" icon-left="lucide-printer" :label="__('Print')" @click="print()" />
			</div>

			<h3 class="mt-9 text-xl-semibold text-ink-gray-9">{{ __("Readings") }}</h3>
			<p class="mt-1 text-p-lg text-ink-gray-6">{{ plan.pace === "Week" ? __("Tap any week to start there.") : __("Tap any day to start there.") }}</p>
			<button v-if="first" type="button" class="link mt-2 text-lg text-ink-gray-8" @click="showBefore()">{{ plan.pace === "Week" ? __("Show the weeks before") : __("Show the days before") }}</button>
			<ol class="mt-3 divide-y divide-outline-gray-1 border-y border-outline-gray-1">
				<li v-for="{ step, isDone } in shown" :key="step" class="flex items-stretch">
					<button type="button" class="flex min-h-14 min-w-0 flex-1 items-center gap-4 py-2.5 text-start hover:bg-surface-gray-2" @click="read(step)">
						<span class="w-[5em] shrink-0 text-base tabular-nums text-ink-gray-6">{{ getStepName(plan, step) }}</span>
						<span class="min-w-0 flex-1 break-words text-lg leading-snug" :class="isRunning && next!.step === step ? 'font-semibold text-ink-gray-9' : 'text-ink-gray-8'"><bdi>{{ getNames(step) }}</bdi></span>
					</button>
					<button type="button" role="checkbox" class="-me-2.5 flex w-11 shrink-0 items-center justify-center" :aria-checked="isDone" :aria-label="__('{0} is read', [getStepName(plan, step)])" @click="toggle(step, !isDone)">
						<span :class="isDone ? 'lucide-circle-check text-[var(--accent)]' : 'lucide-circle text-ink-gray-5'" class="size-6" aria-hidden="true" />
					</button>
				</li>
			</ol>
			<Button v-if="first + limit < plan.readings.length" size="lg" class="big mt-4 w-full" :label="__('More')" @click="limit += PAGE" />

			<div class="mt-5 flex flex-wrap gap-x-6">
				<button v-if="progress && !isStopped(progress)" type="button" class="link text-lg text-ink-gray-8" @click="stop()">{{ __("Stop this plan") }}</button>
				<template v-if="isOwn(name) && !plan.removed">
					<button type="button" class="link text-lg text-ink-gray-8" @click="openSheet('makeplan', { name })">{{ __("Change it") }}</button>
					<button type="button" class="link text-lg text-ink-red-7" @click="remove()">{{ __("Take it off my list") }}</button>
				</template>
			</div>
		</template>
	</div>

	<!-- The sheet of paper: a box for each reading, and the address as a code. -->
	<div v-if="plan" class="hidden text-[#171717] print:block" aria-hidden="true">
		<div class="flex items-start justify-between gap-6">
			<div>
				<p class="quote text-[20pt] leading-tight">{{ getTitle(plan) }}</p>
				<p class="mt-1 text-[11pt]">{{ getAbout(plan) }}</p>
			</div>
			<Qr v-if="!isOnlyHere(name)" class="!w-[2.6cm] shrink-0" :text="getPlanAddress(name)" :label="getTitle(plan)" />
		</div>
		<ol class="mt-4 columns-2 gap-8 text-[10.5pt] leading-[1.7]">
			<li v-for="(_reading, place) in plan.readings" :key="place" class="flex items-baseline gap-2 [break-inside:avoid]">
				<span class="size-[3mm] shrink-0 mt-[0.35em] self-start border border-[#525252]" />
				<span>{{ getStepName(plan, place + 1) }}: {{ getNames(place + 1) }}</span>
			</li>
		</ol>
	</div>
</template>

<script setup lang="ts">
import { Button, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { getOwnBible } from "@/data/boot";
import { choose, chooseNext, getPlan, getProgress, getReason, isGone, isOnlyHere, isOwn, loadPlan, savePlan, startPlan, stopPlan, tick } from "@/data/plans";
import { EMPTY, getDone, isStopped } from "@/data/progress";
import { getName as getPassageName, getNextReading, getOpen, getPassages } from "@/data/readings";
import { __ } from "@/data/translate";
import Drawing from "@/parts/Drawing.vue";
import Qr from "@/parts/Qr.vue";
import TopBar from "@/parts/TopBar.vue";
import { getAbout, getPlanAddress, getStepName, getTitle } from "@/plan";
import { getOwnAddress } from "@/read";
import { moveTo, openSheet } from "@/ui";

const PAGE = 60;

const props = defineProps<{ name: string }>();
const router = useRouter();
const plan = computed(() => getPlan(props.name));
const progress = computed(() => getProgress(props.name));
const done = computed(() => getDone(progress.value ?? EMPTY));
const next = computed(() => plan.value && getNextReading(plan.value.readings, done.value));
const isFinished = computed(() => Boolean(progress.value && !next.value));
const isRunning = computed(() => Boolean(progress.value && !isStopped(progress.value) && next.value));

const getName = (passage: string) => {
	const bible = getOwnBible();
	return bible ? getPassageName(bible, passage) : passage;
};
const getNames = (step: number) => getPassages(plan.value!.readings, step).map(getName).join(", ");

/* A long plan opens near the reading that comes next. */
const first = ref(0);
const limit = ref(PAGE);
const shown = computed(() => {
	const { readings } = plan.value!;
	const steps = readings.map((_reading, place) => place + 1).slice(first.value, first.value + limit.value);
	return steps.map((step) => ({ step, isDone: !getOpen(readings, step, done.value).length }));
});

function showBefore(): void {
	const count = Math.min(first.value, PAGE);
	first.value -= count;
	limit.value += count;
}

const failed = ref(false);
async function load(): Promise<void> {
	failed.value = false;
	await loadPlan(props.name).catch(() => (failed.value = true));
}
watch(
	() => props.name,
	() => {
		moveTo(0);
		load();
	},
	{ immediate: true },
);
watch(
	() => Boolean(plan.value),
	(isHere) => {
		if (!isHere) return;
		first.value = Math.max(0, (next.value?.step ?? 1) - 4);
		document.title = `${getTitle(plan.value!)}, Bibleit`;
	},
	{ immediate: true },
);

function read(step: number): void {
	const passages = getPassages(plan.value!.readings, step);
	choose(props.name, step);
	router.push(getOwnAddress(getOpen(plan.value!.readings, step, done.value)[0] ?? passages[0]));
}
function start(): void {
	if (isRunning.value) return read(next.value!.step);
	if (done.value.length) return openSheet("goon", { name: props.name });
	begin();
}
function begin(): void {
	startPlan(props.name, true);
	router.push(getOwnAddress(chooseNext(props.name)));
}
function toggle(step: number, isDone: boolean): void {
	const ticks = getPassages(plan.value!.readings, step).map((_passage, place) => `${step}.${place + 1}`);
	tick(props.name, ticks, isDone);
}
function stop(): void {
	stopPlan(props.name);
	toast.success(__("The plan is stopped"));
}
function remove(): void {
	savePlan({ ...plan.value! }, props.name, true);
	if (progress.value) stopPlan(props.name);
	toast.success(__("The plan is off your list"));
	router.replace("/today");
}
const print = () => window.print();
</script>
