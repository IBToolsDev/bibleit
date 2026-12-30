<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<div v-if="current || isOver" class="mb-6 print:hidden">
		<Button v-if="current" size="lg" variant="solid" class="big w-full px-5" icon-left="lucide-check" :label="__('Done')" @click="tickPassage()" />
		<p v-else class="flex min-h-12 flex-wrap items-center gap-x-3 text-lg-medium text-ink-gray-9" role="status">
			<span class="lucide-check size-5 text-[var(--accent)]" aria-hidden="true" />
			{{ isWeekly ? __("That was this week’s reading") : __("That was today’s reading") }}
			<button type="button" class="link text-lg text-ink-gray-8" @click="undoFinish()">{{ __("Undo") }}</button>
		</p>
	</div>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";

import { findReading, finish, finished, getPlan, undoFinish } from "@/data/plans";
import { getChapters } from "@/data/readings";

/** Done, under the last chapter of a passage of a plan. */
const props = defineProps<{ bible: string; chapter: string }>();
const router = useRouter();
const isLast = (passage?: string) => Boolean(passage) && getChapters(passage!).at(-1) === props.chapter;
const isOver = computed(() => isLast(finished.value?.passage));
const isWeekly = computed(() => getPlan(finished.value!.plan)?.pace === "Week");
const current = computed(() => {
	const found = isOver.value ? undefined : findReading(props.chapter);
	return isLast(found?.passage) ? found : undefined;
});

function tickPassage(): void {
	const next = finish(current.value!);
	if (next) router.push(`/${props.bible}/${next}`);
}
</script>
