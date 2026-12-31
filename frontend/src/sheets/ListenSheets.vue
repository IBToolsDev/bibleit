<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="listen" :title="about ? __('Listen to {0}', [getChapterTitle(about.bible, about.chapter)]) : __('Listen')">
		<p v-if="isFirst" class="mb-2 text-p-lg text-ink-gray-8">{{ getOrigin() }}</p>
		<template v-else-if="track">
			<!-- The place in a sound goes from left to right in every language. Large text in the browser takes no room at the sides. -->
			<div dir="ltr" class="mx-[calc(20px-1.25rem)]">
				<Slider class="!h-11" size="md" dir="ltr" data-no-sheet-drag :model-value="[moved ?? player.second]" :max="player.length || 1" :disabled="!player.length" :aria-label="__('Place in the chapter')" :aria-valuetext="spoken" @focusin="speak()" @update:model-value="move" @value-commit="(value: number[]) => seek(value[0])" @lostpointercapture="moved = null" />
				<div class="-mt-1.5 flex justify-between text-base tabular-nums text-ink-gray-6" aria-hidden="true">
					<span>{{ getClock(moved ?? player.second) }}</span><span v-if="player.length">{{ getClock(player.length) }}</span>
				</div>
				<div class="mx-auto mb-5 mt-1 flex max-w-[20rem] items-center justify-between">
					<template v-for="({ label, icon, seconds, run }, place) in controls" :key="icon">
						<PlayButton v-if="place === 2" class="size-[64px] bg-surface-gray-10 text-ink-base" />
						<button type="button" class="control" :disabled="!label" :aria-disabled="!run" :aria-label="label" @click="run?.()">
							<span :class="icon" aria-hidden="true" /><span v-if="seconds" class="seconds" aria-hidden="true">{{ seconds }}</span>
						</button>
					</template>
				</div>
				<TabButtons dir="ltr" class="segments mb-2 w-full" size="md" fluid :model-value="player.speed" :options="SPEEDS.map((speed) => ({ label: getSpeedName(speed), value: speed }))" :aria-label="__('Speed')" @update:model-value="(speed) => setSpeed(Number(speed))" />
			</div>
			<div role="status">
				<p v-if="player.problem" class="my-2 flex flex-wrap items-center justify-center gap-x-3 text-p-lg text-ink-gray-8">
					{{ getProblem() }} <button v-if="player.problem === 'other'" type="button" class="link text-lg-medium" @click="play()">{{ __("Try again") }}</button>
				</p>
			</div>
			<Row icon="lucide-moon" :label="__('Sleep timer')" :value="player.until ? __('until {0}', [getTime(player.until)]) : getTimerName(player.timer)" @click="openSheet('timer')" />
		</template>
		<Row v-if="about" icon="lucide-mic" :label="__('Who reads')" :about="getReaderName(about.recording)" @click="openSheet('readers')" />
		<p v-if="!isFirst" class="mt-3 text-p-base text-ink-gray-6">{{ getOrigin() }}</p>
		<template v-if="isFirst" #actions>
			<Button size="lg" variant="solid" class="big w-full" icon-left="lucide-play" :label="__('Play')" @click="begin()" />
		</template>
	</FormSheet>

	<FormSheet name="readers" :title="__('Who reads')">
		<template v-if="about">
			<Row v-for="one in getRecordings(about.bible, about.chapter)" :key="one.reader" :label="one.reader" :about="__(one.credit)" :aria-pressed="one === about.recording" @click="pickReader(one.reader)">
				<span v-if="one === about.recording" class="lucide-check size-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
			</Row>
		</template>
	</FormSheet>

	<FormSheet name="timer" :title="__('Sleep timer')">
		<Row v-for="timer in TIMERS" :key="timer" :label="getTimerName(timer)" :aria-pressed="timer === player.timer" @click="pickTimer(timer)">
			<span v-if="timer === player.timer" class="lucide-check size-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
		</Row>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Slider, TabButtons } from "frappe-ui";
import { computed, ref, watch } from "vue";

import { getChapterTitle } from "@/data/bible";
import { SPEEDS, TIMERS, type Timer, after, before, chooseReader, listen, play, player, seek, setSpeed, setTimer, skip, track, turn } from "@/data/player";
import { chooseRecording, getReaderName, getRecordings } from "@/data/recordings";
import { __ } from "@/data/translate";
import { getClock, getDuration, getOrigin, getProblem, getSpeedName, getTime, getTimerName } from "@/listen";
import FormSheet from "@/parts/FormSheet.vue";
import PlayButton from "@/parts/PlayButton.vue";
import Row from "@/parts/Row.vue";
import { closeSheet, openSheet, sheet } from "@/ui";

/** Whoever has never listened on this device first reads where the sound comes from. */
const isFirst = ref(false);
watch(
	() => sheet.open,
	(name) => {
		if (name !== "listen") return;
		isFirst.value = !player.isTold;
		speak();
	},
);
/** The chapter that Read shows, and later what is open in the player. */
const about = computed(() => {
	const { bible, passage: chapter } = sheet;
	const recording = isFirst.value && bible ? chooseRecording(bible, chapter, player.readers[bible.name]) : undefined;
	return recording ? { bible: bible!, chapter, recording } : track.value;
});
function begin(): void {
	const { bible, chapter } = about.value!;
	closeSheet();
	listen(bible, chapter);
}

const controls = computed(() => [
	{ label: getTurnName(before.value), icon: "lucide-skip-back size-[24px]", run: before.value ? () => turn(before.value) : undefined },
	{ label: __("15 seconds back"), icon: "lucide-rotate-ccw size-[32px]", seconds: 15, run: player.length ? () => skip(-15) : undefined },
	{ label: __("15 seconds forward"), icon: "lucide-rotate-cw size-[32px]", seconds: 15, run: player.length ? () => skip(15) : undefined },
	{ label: getTurnName(after.value), icon: "lucide-skip-forward size-[24px]", run: after.value ? () => turn(after.value) : undefined },
]);
const getTurnName = (chapter?: string) => (chapter ? getChapterTitle(track.value!.bible, chapter) : "");

/* While the person drags the knob, the sound goes on. It jumps once, when they let go. A key jumps at once: the sound is
 * there already when the slider tells its new place. */
const moved = ref<number | null>(null);
function move(value?: number[]): void {
	moved.value = value![0] === player.second ? null : value![0];
	speak();
}

/* A screen reader says each new value of the slider that has the focus, over the voice that reads. So the words change
 * only when the person comes to it or moves it. */
const spoken = ref("");
function speak(): void {
	spoken.value = __("{0} of {1}", [getDuration(moved.value ?? player.second), getDuration(player.length)]);
}
watch(
	() => [player.second, player.length],
	() => document.activeElement?.role !== "slider" && speak(),
);

function pickReader(reader: string): void {
	chooseReader(about.value!.bible, reader);
	openSheet("listen");
}
function pickTimer(timer: Timer): void {
	setTimer(timer);
	openSheet("listen");
}
</script>

<style>
.control {
	position: relative;
	display: flex;
	width: 48px;
	height: 48px;
	align-items: center;
	justify-content: center;
	border-radius: 9999px;
	color: var(--ink-gray-8);
}
.control:hover {
	background-color: var(--surface-gray-2);
}
/* A button that is only out of use while a chapter loads is not "disabled", or the keys would lose their place on it. */
.control[aria-disabled="true"] {
	opacity: 0.35;
}
.control .seconds {
	position: absolute;
	font-size: 10px;
	font-weight: 600;
	line-height: 1;
}
</style>
