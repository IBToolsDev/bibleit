<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<div class="print:hidden" :class="reading || isOver ? 'mb-6' : ''">
		<div v-if="reading && isLast(reading.passage)" class="flex gap-2.5" :class="isTogether ? 'flex-col-reverse' : 'flex-col'">
			<Button size="lg" :variant="isTogether ? 'subtle' : 'solid'" class="big w-full px-5" icon-left="lucide-check" :label="__('Done')" @click="tickPassage()" />
			<Button v-if="canFinishTogether(reading)" size="lg" :variant="isTogether ? 'solid' : 'subtle'" class="big w-full px-5" icon-left="lucide-users-round" :label="__('We read it together')" @click="finishTogether(reading)" />
		</div>
		<p v-else-if="reading" class="text-p-lg text-ink-gray-7">{{ __("This reading goes on to {0}", [getChapterTitle(bible, getChapters(reading.passage).at(-1)!)]) }}</p>
		<!-- It is always there, so that a screen reader says what comes into it. -->
		<div role="status">
			<p v-if="isOver" class="flex min-h-12 flex-wrap items-center gap-x-3 text-lg-medium text-ink-gray-9">
				<span class="lucide-check size-5 text-[var(--accent)]" aria-hidden="true" />
				{{ isGroupKey(finished!.plan) ? __("That was the group’s reading") : isWeekly ? __("That was this week’s reading") : __("That was today’s reading") }}
				<button type="button" class="link text-lg text-ink-gray-8" @click="undoFinish()">{{ __("Undo") }}</button>
			</p>
		</div>
	</div>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

import { type Bible, getChapterTitle } from "@/data/bible";
import { isGroupKey } from "@/data/group";
import { canFinishTogether, findGroup, findReading, finish, finishTogether, finished, getPlan, undoFinish } from "@/data/plans";
import { getChapters } from "@/data/readings";

/** The end of a passage of a plan, with Done under its last chapter. */
const props = defineProps<{ bible: Bible; chapter: string }>();
const route = useRoute();
const router = useRouter();
const isLast = (passage?: string) => Boolean(passage) && getChapters(passage!).at(-1) === props.chapter;
const isOver = computed(() => isLast(finished.value?.passage));
const isWeekly = computed(() => getPlan(finished.value!.plan)?.pace === "Week");
const reading = computed(() => (isOver.value ? undefined : findReading(props.chapter)));

/** A group that has read together does it again, so that button comes first. */
const isTogether = computed(() => Boolean(reading.value && canFinishTogether(reading.value) && findGroup(reading.value.plan)!.read_together));

function tickPassage(): void {
	const next = finish(reading.value!);
	if (next) router.push({ path: `/${props.bible.name}/${next}`, query: route.query });
}
</script>
